---
description: "Mandatory current Microsoft Foundry architecture, research, region, project, model, agent, and validation rules"
applyTo: "**/*.agent.md, **/.github/skills/**/SKILL.md, **/generated-scenarios/**/*.bicep, **/generated-scenarios/**/*.md"
---

# Microsoft Foundry Instructions

Use these rules whenever a scenario includes Microsoft Foundry, Foundry Models,
Foundry Agent Service, Azure OpenAI, agents, model deployments, or an AI chatbot.

## Research Current Technology First

Foundry changes quickly. Do not rely on remembered product names, resource
models, SDK versions, API versions, model versions, regions, or quotas.

Before selecting a provisional local design:

1. Search current Microsoft Learn documentation for the requested Foundry
   capabilities, project model, SDK, agents API, model, and deployment type.
2. Fetch and read the high-value Learn pages found by the search.
3. Query current AVM metadata and Azure resource schemas before generating
   Bicep.
4. Record supported provisional model/version/deployment type
   from official public documentation. Reuse supplied preferences or delegated choices;
   do not block local construction on deployment account, quota or budget decisions.
   The default chat model is the newest full GPT pinned in `infra\default-model.json`
   (`python scripts\default_model.py`); never name a chat model in instructions or templates.
5. Record the evidence date, URLs, requested regions and candidate regions in
   `00-region-availability.json`.

For local-only work, mark evidence `provisional_local_design`, leave unknown subscription
fields and `selectedRegion` null, and record `provisionalRegion` and outstanding live checks.
Public documentation is design evidence, never proof of deployment availability.
Before authorized deployment preparation, confirm the selected account, subscription and tenant,
then query live quota/capacity and policy for candidate regions. Replace provisional evidence
with actual dated results before claiming deployment readiness. Do not query Azure without permission.

If current official documentation conflicts with repository guidance, current
Microsoft documentation controls. Update the affected repository guidance in
the same change.

## Use Foundry Resources and Projects

For greenfield solutions, use the current Microsoft Foundry resource model:

- One `Microsoft.CognitiveServices/accounts` Foundry resource.
- One direct child Foundry project under that resource.
- Model deployments, Agent Service configuration, connections, identity,
  RBAC, and application settings associated with that resource and project.
- The current Foundry project endpoint consumed by the application.

Do not create an Azure AI Hub or hub-based project for a new scenario. In
particular, greenfield output must not contain:

- `Microsoft.MachineLearningServices/workspaces` with hub or project kinds.
- `aiHub`, `hubName`, `hubResourceId`, or equivalent hub modules and outputs.
- Azure Machine Learning hub SDK or CLI workflows.
- Classic Foundry project endpoints or SDKs when a current replacement exists.

Hub-based projects are a legacy migration concern. Generate or preserve one
only when the user explicitly requests maintenance or migration of an existing
hub-based solution. Document the exception and the migration path to a current
Foundry project.

## Validate One Deployable Region

The following live checks are deployment-preparation gates, not local-construction prerequisites.
Ask the user for the test region and check it with `python scripts\regions.py check`; any region not blocked
for the design is allowed. Validate all of the following in the target
subscription and tenant:

- Foundry resource and project availability.
- Foundry Agent Service and every required tool or feature.
- Exact model name, version, deployment type, SKU, quota, and live capacity.
- Every supporting Azure resource and selected SKU.
- Subscription-specific access to required availability-zone features, not just public regional support.
- Compute exact SKU restrictions and family/total regional vCPU plus VM-count quota headroom for aggregate
  scale/surge demand. Use Microsoft.Web quota for App Service workers, not Compute VM-family quota.
- Azure Policy and provider registration constraints.

Use one common region for the complete resource set.
Report incompatible requirements, unavailable capacity or missing evidence as blockers; do not silently
substitute a region or model or invent a multi-region exception.

The machine-readable evidence file must contain:

- `subscriptionName`, `subscriptionId`, `tenantId`, and `checkedAtUtc`.
- `requestedRegions`, `candidateRegions`, and `selectedRegion`.
- One result per resource, feature, model, version, deployment type, and SKU.
- Quota and capacity evidence for the selected model.
- Rejection reasons for every unsuccessful candidate.
- The final recommendation and any assumptions that still need confirmation.

Requirements, architecture, Bicep, package and deployment procedures must read
the same evidence file. They must not replace its selected region from memory
or from a static default.
The conductor delegates these checks through validation/deployment specialists and integrates actual results.
The portal displays their status; it does not impose a second evidence schema or repeat the service research.
Read-only target discovery alone is not this validation. Unknown or failing eligibility must not be called passed.

## Phase-specific end-to-end output

Follow `.github/skills/hack-builder-workflow/SKILL.md`. Phase A proves the root
reference only. Explicit scenario approval unlocks package authoring; a separate
event rollout request unlocks coach/team deployments. Do not require packages
or deployed teams to review a reference scenario.

The workflow also supports explicit historical user attestation for a successful reference
whose one-off environment was deleted and cannot be recovered. Use its distinct evidence type
and normal fingerprint/approval guard. Never invent per-check success or treat the attestation
as subscription capacity, current deployment readiness or independent runtime verification.

A complete coach solution includes all of these outcomes:

- Foundry resource and direct child project.
- A deployable, usable model deployment.
- The selected entry agent/workflow and any required specialists, or idempotent creation automation.
- A coach solution web application with a real chat endpoint that invokes the
  orchestrator through managed identity.
- During requested event rollout only, one isolated participant deployment per manifest team.

Do not create an Azure-hosted progress-tracking application. The repository's
lightweight LOCAL visualization portal is tooling, not the scenario app.
It hands the brief to the real VS Code conductor, displays conductor-written JSON status
and serves files/ZIP exports. Explicit decision controls relay actual review-bound user responses;
the conductor verifies and records them. The portal never executes tasks, approves on behalf of a user or deploys.
This does not remove a solution application participants build in the challenges.

Foundry runtime orchestrator/specialist agents mentioned below are deployed
business-solution components, distinct from the fixed Copilot implementation-specialist roster.
Follow the [delegation contract](../skills/hack-builder-workflow/references/delegation-contract.md):
only the conductor uses native `task`, specialists use existing skills without nested delegation.
Only the conductor updates shared state and integrates evidence; no routine architecture/challenge approval.
The normal gates are Azure deployment scope, functional suitability and GitHub publication.
Apply the [reusable support and creation contract](
../skills/hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract).
Use the operator-configured high-capability authoring model consistently without pins or claims of host changes;
deployed model policy is separate and unchanged.
Conductor-owned Creation review retains `local-validation`; no separate local scenario-test subagent/gates.
Build once on the authorized cloud path or reuse a reviewed unchanged image; verify real behavior after deployment.
Generated project/model/agent IDs and endpoints are completion evidence after their producer, not circular ready gates.
Composition runs automatically in the same orchestrator conversation only after actual suitability approval.
Task contracts/reports and static tests do not prove live Foundry calls, permissions or actual agent invocation.

Do not accept a placeholder-only coach chatbot. Missing project endpoint,
model deployment, agent ID, or agent automation is a failed completion gate.
The participant starter follows policy ownership and the confirmed learner/coach provisioning inventory.
The starter provides the Foundry account; learners create projects. Omit other resources only when consistent with
policy and an explicit, instructed learner task or documented exclusion. Do not apply a blanket Foundry omission.

## Completion Evidence

Before claiming success, verify and record:

1. The deployed resource is a Foundry resource and has a direct child project.
2. No hub resource exists unless an explicit legacy exception was approved.
3. The selected model deployment accepts a test inference.
4. The selected entry agent/workflow and required specialists exist and can be invoked.
5. The coach chatbot returns a grounded response through its deployed URL.
6. During requested event rollout, every manifest team resource group exists, is isolated, and has a reachable
   application URL when the package includes an application.
7. After requested event rollout, the deployment manifest contains no `planned` or `deploying` status and no
   null application URL required by the package contract.

Use representative deployed workflow evidence, with Playwright where useful, and Azure queries for resource,
project, model, agent, quota, capacity, and deployment evidence.
Do not require screenshots of every Azure blade.

For a pattern-scoped scenario, apply the
[agentic runtime contract](../skills/az-scenario-requirements/references/agentic-patterns.md).
Prove its business outcome and coordination-specific failure with actual traces/results.
A single bounded agent is valid when adequate; do not provision a fixed specialist roster.
Pattern names are not evidence of native Foundry or low-code feature support.

## Current Official References

- [What is Microsoft Foundry?](https://learn.microsoft.com/azure/foundry/what-is-foundry)
- [Create a Foundry project](https://learn.microsoft.com/azure/foundry/how-to/create-projects)
- [Deploy a Foundry resource with Bicep](https://learn.microsoft.com/azure/foundry/how-to/create-resource-template)
- [Foundry regional availability](https://learn.microsoft.com/azure/foundry/reference/region-support)
- [Azure OpenAI quota and capacity](https://learn.microsoft.com/azure/foundry/openai/quotas-limits)

These links are starting points, not cached truth. Search and fetch them again
at generation time and follow newer official guidance when available.
