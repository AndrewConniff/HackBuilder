"""P15 Blackboard: agents add findings to one shared case file. A write based on old data is refused, then retried.

Needs STATE_ACCOUNT_URL and STATE_CONTAINER. It reuses the scenario's Storage account.
"""

import asyncio
import json
import os
import sys
from datetime import datetime, timezone

from azure.core import MatchConditions
from azure.core.exceptions import HttpResponseError
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobClient

from common import role

KINDS = {"fact", "question", "decision"}


class Board:
    def __init__(self, case_id: str, blob=None):
        self.blob = blob or BlobClient(os.environ["STATE_ACCOUNT_URL"], os.environ["STATE_CONTAINER"],
                                       f"boards/{case_id}.json", credential=DefaultAzureCredential())

    def create(self, goal: str) -> None:
        self.blob.upload_blob(json.dumps({"goal": goal, "entries": []}), overwrite=True)

    def read(self) -> tuple[dict, str]:
        download = self.blob.download_blob()
        return json.loads(download.readall()), download.properties.etag

    def add(self, author: str, kind: str, text: str, source: str, tries: int = 4) -> int:
        """Append one entry. Entries are never edited, so conflicting findings stay visible."""
        if kind not in KINDS or not text.strip() or not source.strip():
            raise ValueError("An entry needs a known kind, text and a source.")
        for _ in range(tries):
            board, etag = self.read()
            board["entries"].append({"id": len(board["entries"]) + 1, "author": author, "kind": kind, "text": text,
                                     "source": source, "at": datetime.now(timezone.utc).isoformat()})
            try:
                self.blob.upload_blob(json.dumps(board), overwrite=True, etag=etag,
                                      match_condition=MatchConditions.IfNotModified)
                return len(board["entries"])
            except HttpResponseError as error:
                if error.status_code != 412:  # 412: someone wrote first, so read again and add to the new version.
                    raise
        raise RuntimeError("The board is too busy. Try again.")


async def main(goal: str) -> None:
    board = Board("REC-1042")
    board.create(goal)
    agents = {"finder": "Add one new fact from the case, or say NOTHING NEW.",
              "checker": "Read the board. Raise one question that is not answered yet, or say NOTHING NEW.",
              "closer": "Read the board. State the decision the facts support, and what is still open."}
    for name, instructions in agents.items():
        state, _ = board.read()
        reply = (await role(name, instructions).run(json.dumps(state))).text
        if "NOTHING NEW" not in reply:
            kind = {"finder": "fact", "checker": "question", "closer": "decision"}[name]
            board.add(name, kind, reply, source="case file")
    print(json.dumps(board.read()[0], indent=2))


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "Decide whether REC-1042 is a duplicate charge."))
