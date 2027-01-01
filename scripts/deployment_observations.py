"""Separate pending Azure observations from provisioning and functional acceptance."""

from __future__ import annotations

import re
from datetime import datetime
from urllib.parse import urlparse


WAIT_KINDS = {
    "platform-logs": False,
    "application-telemetry": False,
    "rbac-propagation": True,
    "identity-replication": True,
    "service-readiness": True,
    "grounding-indexing": True,
    "dns-propagation": True,
}

FOUNDRY_RAI_FLAGS = {
    "Microsoft.CognitiveServices/LegalTerms.TextAnalytics.TAForHealthRAITermsAccepted",
    "Microsoft.CognitiveServices/LegalTerms.TextAnalytics.TAForPIIRAITermsAccepted",
    "Microsoft.CognitiveServices/LegalTerms.ComputerVision.SpatialAnaysisRAITermsAccepted",
}


def foundry_metadata_warning(resource: dict, delta: dict) -> str | None:
    """Recognize the reviewed omission prediction, without asserting preservation or legal acceptance."""
    identifier = resource.get("resourceId")
    if (resource.get("changeType") != "Modify" or not isinstance(identifier, str)
            or not re.fullmatch(
                r"/subscriptions/[^/]+/resourcegroups/[^/]+/providers/microsoft\.cognitiveservices/accounts/[^/]+",
                identifier, re.IGNORECASE,
            )):
        return None
    flags = delta.get("before")
    if (delta.get("path") != "properties.armFeatures" or delta.get("propertyChangeType") != "Delete"
            or "after" not in delta or delta["after"] is not None or delta.get("children") not in (None, [])
            or not isinstance(flags, list) or not flags
            or any(not isinstance(flag, str) or flag not in FOUNDRY_RAI_FLAGS for flag in flags)):
        return None
    before, after = resource.get("before"), resource.get("after")
    for payload in (before, after):
        if (not isinstance(payload, dict) or payload.get("kind") != "AIServices"
                or not isinstance(payload.get("properties"), dict)):
            return None
    if (before["properties"].get("armFeatures") != flags or "armFeatures" in after["properties"]
            or not isinstance(after.get("identity"), dict) or after["identity"].get("type") != "SystemAssigned"
            or after["properties"].get("disableLocalAuth") is not True
            or after["properties"].get("allowProjectManagement") is not True):
        return None
    return (
        f"Foundry parent {identifier}: what-if predicts omission of existing properties.armFeatures metadata. "
        "This is an unverified warning, not a confirmed Azure failure; the reviewed deployment may proceed. "
        "After deployment, verify the parent managed identity and direct-child project creation. "
        "Flag preservation is not proven and no legal/Responsible-AI acceptance is recorded. "
        "Guidance: https://learn.microsoft.com/azure/azure-resource-manager/templates/deploy-what-if"
    )


def pending_checks(value: object, *, functional_acceptance: bool = False) -> list[dict]:
    """Validate reported waits without executing, waiving or passing their checks."""
    if not isinstance(value, list):
        raise ValueError("deferredChecks must be an array.")
    names = set()
    for item in value:
        if (not isinstance(item, dict) or item.get("status") != "pending"
                or not isinstance(item.get("kind"), str) or item["kind"] not in WAIT_KINDS):
            raise ValueError("Deferred checks require a known wait kind and explicit pending status.")
        for field in ("name", "resource", "evidence", "expectedWait", "manualValidation", "owner", "source"):
            if not isinstance(item.get(field), str) or not item[field].strip() or len(item[field]) > 2000:
                raise ValueError(f"Deferred check requires a bounded nonempty {field}.")
        if item["name"] in names:
            raise ValueError("Deferred check names must be unique.")
        names.add(item["name"])
        source = urlparse(item["source"])
        if source.scheme != "https" or not source.netloc:
            raise ValueError("Deferred checks require an HTTPS guidance source.")
        try:
            retry = datetime.fromisoformat(item["retryAfterUtc"].replace("Z", "+00:00"))
        except (KeyError, AttributeError, TypeError, ValueError) as error:
            raise ValueError("Deferred checks require retryAfterUtc with an explicit UTC offset.") from error
        if retry.utcoffset() is None:
            raise ValueError("Deferred checks require retryAfterUtc with an explicit UTC offset.")
        if functional_acceptance and WAIT_KINDS[item["kind"]]:
            raise ValueError("Pending access, identity, service, DNS or grounding checks block dependent acceptance.")
    return value


def user_messages(checks: list[dict]) -> list[str]:
    """Render actionable warnings for the conductor to relay to the user."""
    return [
        f"Pending validation: {item['name']} on {item['resource']}. "
        f"Expected wait: {item['expectedWait']}. Recheck after {item['retryAfterUtc']}; owner: {item['owner']}. "
        f"Manual validation: {item['manualValidation']}. Independent authorized deployment can continue; "
        "this check has not passed."
        for item in checks
    ]
