"""Render reusable Foundry request-path layouts; this does not inspect or provision Azure."""

from __future__ import annotations

import argparse
from pathlib import Path


def render(output: Path, title: str) -> None:
    """Render architecture/runtime PNGs from this shared source without replacing existing diagrams."""
    from diagrams import Cluster, Diagram, Edge
    from diagrams.azure.compute import ContainerApps
    from diagrams.azure.identity import ManagedIdentities
    from diagrams.azure.ml import CognitiveServices
    from diagrams.azure.storage import BlobStorage
    from diagrams.onprem.client import Users

    names = ("03-architect-diagram", "04-runtime-diagram")
    if any((output / f"{name}.png").exists() for name in names):
        raise FileExistsError("Choose a new diagram output folder; existing diagrams are preserved.")
    output.mkdir(parents=False, exist_ok=True)
    graph = {
        "fontsize": "18",
        "pad": "0.5",
        "nodesep": "0.8",
        "ranksep": "1.1",
        "bgcolor": "white",
    }
    with Diagram(
        f"{title}\nRequest-path architecture",
        filename=str(output / names[0]),
        show=False,
        direction="TB",
        graph_attr=graph,
    ):
        user = Users("Participant\nlocal demo account")
        operator = Users("Operator\nexisting CLI identity")
        with Cluster("Azure request-path preset"):
            app = ContainerApps("Business app\nConsumption")
            identity = ManagedIdentities("Workload identity")
            data = BlobStorage("Private Blob containers\nsynthetic data / app state")
            agent = CognitiveServices("Foundry resource\nproject and named agent")
        user >> Edge(label="HTTPS / app session") >> app
        operator >> Edge(label="Scoped initialization", style="dashed") >> data
        app >> Edge(label="Assigned identity", style="dashed") >> identity
        identity >> Edge(label="Scoped Blob roles", style="dashed") >> data
        identity >> Edge(label="Project access", style="dashed") >> agent
        app >> Edge(label="Authenticated data") >> data
        app >> Edge(label="Real agent invocation") >> agent
    with Diagram(
        f"{title}\nRuntime request",
        filename=str(output / names[1]),
        show=False,
        direction="TB",
        graph_attr=graph,
    ):
        user = Users("1. Sign in\nand submit a question")
        app = ContainerApps("2. Authorize\nand validate input")
        data = BlobStorage("3. Read allowed\nsynthetic records")
        agent = CognitiveServices("4. Named agent\nmanaged-identity call")
        result = Users("5. View completed text\nor an explicit failure")
        user >> app
        app >> Edge(label="Read") >> data
        data >> Edge(label="Allowed records") >> app
        app >> Edge(label="Question + records") >> agent
        agent >> Edge(label="Completed text / error") >> app
        app >> Edge(label="Encoded text / visible error") >> result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--title", default="Foundry business app")
    args = parser.parse_args()
    render(args.output, args.title)
    print(f"Rendered request-path presets in {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
