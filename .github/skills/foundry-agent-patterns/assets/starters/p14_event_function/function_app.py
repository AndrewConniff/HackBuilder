"""P14 Event-driven agent: Event Grid starts an Azure Function, which calls one Foundry agent once per event.

App settings: FOUNDRY_PROJECT_ENDPOINT, AGENT_NAME, AGENT_VERSION, STATE_ACCOUNT_URL, STATE_CONTAINER.
The function's managed identity needs Foundry User on the project and Storage Blob Data Contributor on the account.
"""

import json
import logging
import os
import re

import azure.functions as func
from azure.ai.projects import AIProjectClient
from azure.core.exceptions import ResourceExistsError
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobClient, BlobServiceClient

app = func.FunctionApp()
WANTED = {"Microsoft.Storage.BlobCreated"}
READABLE, MAX_BYTES = (".txt", ".md", ".json", ".csv"), 200_000


def state_blob(event_id: str, suffix: str):
    service = BlobServiceClient(os.environ["STATE_ACCOUNT_URL"], credential=DefaultAzureCredential())
    safe = re.sub(r"[^A-Za-z0-9-]", "-", event_id)
    return service.get_blob_client(os.environ["STATE_CONTAINER"], f"events/{safe}.{suffix}.json")


def is_own_file(subject: str) -> bool:
    """Files that this function writes must never start it again."""
    return f"/containers/{os.environ['STATE_CONTAINER']}/" in subject


def read_file(url: str) -> str:
    if not url.lower().endswith(READABLE):
        return "The file type cannot be read here. Report the file name and ask a person to open it."
    blob = BlobClient.from_blob_url(url, credential=DefaultAzureCredential())
    return blob.download_blob(offset=0, length=MAX_BYTES).readall().decode("utf-8", errors="replace")


def claim(event_id: str) -> bool:
    """Event Grid can deliver an event more than once. Creating this blob succeeds only the first time."""
    try:
        state_blob(event_id, "claimed").upload_blob(b"{}", overwrite=False)
        return True
    except ResourceExistsError:
        return False


@app.function_name(name="run_agent_on_event")
@app.event_grid_trigger(arg_name="event")
def run_agent_on_event(event: func.EventGridEvent) -> None:
    if event.event_type not in WANTED or is_own_file(event.subject) or not claim(event.id):
        logging.info("skipped event=%s type=%s", event.id, event.event_type)
        return
    try:
        project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=DefaultAzureCredential())
        response = project.get_openai_client().responses.create(
            input=f"A new file arrived: {event.subject}\n\nFile content:\n{read_file(event.get_json()['url'])}",
            extra_body={"agent_reference": {"type": "agent_reference", "name": os.environ["AGENT_NAME"],
                                            "version": os.environ["AGENT_VERSION"]}})
        state_blob(event.id, "result").upload_blob(
            json.dumps({"event": event.id, "response": response.id, "text": response.output_text}), overwrite=True)
    except Exception:
        state_blob(event.id, "claimed").delete_blob()  # Let Event Grid retry, then dead-letter.
        raise
