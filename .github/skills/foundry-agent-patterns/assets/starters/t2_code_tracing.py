"""T2 Tracing from code: send Agent Framework spans, plus one span for your own business step, to the project's
Application Insights resource.

    python t2_code_tracing.py "<question>"
"""

import asyncio
import sys

from azure.ai.projects.telemetry import trace_function

from common import client, role


@trace_function("check_record")
def check_record(record_id: str) -> bool:
    """Parameters and return values of a traced function are always recorded, so pass IDs and never personal data."""
    return record_id.startswith("REC-")


async def main(question: str) -> None:
    await client().configure_azure_monitor()  # Uses the Application Insights resource connected to the project.
    check_record("REC-1042")
    print((await role("traced_agent", "Answer briefly.").run(question)).text)
    print("Open Build > Agents > Traces in 2 to 5 minutes.")


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "What is a duplicate charge?"))
