# <SCENARIO_TITLE>

Build a Microsoft Foundry agent that <ONE_LINE_OUTCOME>.

## Scenario

<UNCHANGED_SCENARIO_TEXT>

**Business scope:** <APPROVED_BUSINESS_UNITS_AND_PERSONAS_OR_GENERIC_INDUSTRY_WORKFLOW>

## Schedule

| Page | Time | Outcome |
| --- | --- | --- |
| [Secure Foundation](Instructions/<INDUSTRY_SLUG>/00-secure-foundation.md) | <CORE_TIME> | Access and baseline |
| [Build the MVP](Instructions/<INDUSTRY_SLUG>/01-build-the-agent.md) | <CORE_TIME> | End-to-end response |
| [Ground It](Instructions/<INDUSTRY_SLUG>/02-ground-it.md) | <CORE_TIME> | Complete core scenario |
| [Optional bonus](Instructions/<INDUSTRY_SLUG>/03-bonus-tools-and-hardening.md) | <BONUS_TIME> | Tools and hardening |
| **Build total** | **150 min** | |

## Prerequisites

| Requirement | Validation |
| --- | --- |
| <REQUIREMENT_ONE> | <VALIDATION_ONE> |
| <REQUIREMENT_TWO> | <VALIDATION_TWO> |

## Security

- Use synthetic data.
- Authenticate with managed identity or `DefaultAzureCredential`.
- Do not place credentials, connection strings, tenant details, subscription
  IDs, or deployed endpoints in instruction content.

## Resources

Use the verified links in [resources.md](resources.md).
