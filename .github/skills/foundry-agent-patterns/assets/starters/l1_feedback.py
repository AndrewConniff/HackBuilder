"""L1 Feedback: record a thumbs up or down against the exact answer it is about.

Call configure() once when the app starts, and record() from the app's server after the person clicks.
Save the response ID, trace ID, span ID and agent version together with each answer you show.
"""

import json
import logging
import os

logger = logging.getLogger("user_feedback")
logger.setLevel(logging.INFO)


def configure() -> None:
    from azure.monitor.opentelemetry import configure_azure_monitor
    configure_azure_monitor(connection_string=os.environ["APPLICATIONINSIGHTS_CONNECTION_STRING"])


def attributes(good: bool, response_id: str, agent: str, version: str, comment: str = "") -> dict:
    fields = {
        "microsoft.custom_event.name": "gen_ai.evaluation.result",
        "gen_ai.evaluation.name": "task_completion",
        "gen_ai.evaluation.score.value": 1.0 if good else 0.0,
        "gen_ai.evaluation.score.label": "pass" if good else "fail",
        "gen_ai.response.id": response_id,
        "gen_ai.agent.name": agent,
        "microsoft.gen_ai.human_evaluation.source": "end_user",
        "microsoft.gen_ai.evaluation.actor.type": "human",
        "internal_properties": json.dumps({
            "gen_ai.evaluation.type": "boolean", "gen_ai.evaluation.min_value": "0.0",
            "gen_ai.evaluation.max_value": "1.0", "gen_ai.evaluation.threshold": "1.0",
            "gen_ai.evaluation.desirable_direction": "increase", "gen_ai.agent.version": version}),
    }
    if comment.strip():
        fields["gen_ai.evaluation.explanation"] = comment.strip()[:500]
    return fields


def record(good: bool, response_id: str, trace_id: str, span_id: str, agent: str, version: str,
           comment: str = "") -> None:
    """Attach the original trace, so the vote appears on the answer and not on the click."""
    from opentelemetry import context, trace
    from opentelemetry.trace import NonRecordingSpan, SpanContext, TraceFlags

    original = SpanContext(trace_id=int(trace_id, 16), span_id=int(span_id, 16), is_remote=True,
                           trace_flags=TraceFlags(TraceFlags.SAMPLED))
    token = context.attach(trace.set_span_in_context(NonRecordingSpan(original)))
    try:
        logger.info("gen_ai.evaluation.result", extra=attributes(good, response_id, agent, version, comment))
    finally:
        context.detach(token)
