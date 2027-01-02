"""L4 Release: create a candidate without serving it, publish it after review, and roll back in one command.

    python l4_release.py status <agent>
    python l4_release.py candidate <agent> <instructions.md>
    python l4_release.py publish <agent> <number> <instructions.md>
    python l4_release.py rollback <agent> <number>

Agent versions never change after creation. By default the newest version is served at once, so `candidate` pins the
version in use before it creates a new one. `publish` refuses a version whose instructions differ from the reviewed file.
"""

import os
import sys
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import AgentEndpointConfig, FixedRatioVersionSelectionRule, VersionSelector
from azure.identity import DefaultAzureCredential


def pinned(details: dict) -> str | None:
    """The version that default routing serves, or None when the agent follows the newest version."""
    selector = (details.get("agent_endpoint") or {}).get("version_selector") or {}
    for rule in selector.get("version_selection_rules") or []:
        version = str(rule.get("agent_version") or "")
        if version and not version.startswith("@"):
            return version
    return None


def newest(details: dict) -> str:
    return str(details["versions"]["latest"]["version"])


def same_text(left: str, right: str) -> bool:
    return " ".join(left.split()) == " ".join(right.split())


def pin(project, agent: str, number: str) -> None:
    project.agents.update_details(agent_name=agent, agent_endpoint=AgentEndpointConfig(
        version_selector=VersionSelector(version_selection_rules=[
            FixedRatioVersionSelectionRule(agent_version=number, traffic_percentage=100)])))


def status(project, agent: str) -> tuple[str, str]:
    details = project.agents.get(agent_name=agent).as_dict()
    return pinned(details) or newest(details), newest(details)


def candidate(project, agent: str, instructions: str) -> str:
    details = project.agents.get(agent_name=agent).as_dict()
    active = pinned(details)
    if active is None:
        active = newest(details)
        pin(project, agent, active)
    definition = project.agents.get_version(agent_name=agent, agent_version=active).definition
    if same_text(definition.instructions or "", instructions):
        raise SystemExit("The instructions did not change, so no candidate was created.")
    definition.instructions = instructions  # Model and tools stay exactly as they are in the active version.
    return project.agents.create_version(agent_name=agent, definition=definition).version


def publish(project, agent: str, number: str, reviewed: str) -> str:
    previous, _ = status(project, agent)
    live = project.agents.get_version(agent_name=agent, agent_version=number).definition.instructions or ""
    if not same_text(live, reviewed):
        raise SystemExit(f"Version {number} does not match the reviewed instructions. Nothing was published.")
    pin(project, agent, number)
    return previous


def main(arguments: list[str]) -> None:
    project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=DefaultAzureCredential())
    match arguments:
        case ["status", agent]:
            active, latest = status(project, agent)
            print(f"active={active} newest={latest}")
        case ["candidate", agent, path]:
            print(candidate(project, agent, Path(path).read_text(encoding="utf-8")))
        case ["publish", agent, number, path]:
            previous = publish(project, agent, number, Path(path).read_text(encoding="utf-8"))
            print(f"published={number} previous={previous}\nTo undo: python l4_release.py rollback {agent} {previous}")
        case ["rollback", agent, number]:
            project.agents.get_version(agent_name=agent, agent_version=number)  # Fails if the version is gone.
            pin(project, agent, number)
            print(f"active={number}")
        case _:
            raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
