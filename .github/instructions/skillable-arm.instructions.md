---
description: "Author Skillable ARM delivery packages compatible with the supplied FBC ACP and central resource policy"
applyTo: "**/azuredeploy*.json, **/Skillable Deployment Package/**"
---

# Skillable ARM and ACP compatibility

## Required inputs and authority

Before authoring or changing a Skillable ARM package, read:

- The supplied [41-633 - FBC_ACP v1.json](<../../41-633 - FBC_ACP v1.json>).
- The [mandatory FBC resource policy][resource-policy] and its linked machine-readable constraints.
- The [Skillable deployment package contract][delivery-contract].
- The approved scenario, starter omission matrix and intended Skillable resource-group mapping.

The supplied JSON is an Azure Policy rule, not an ARM deployment template.
Its top-level `if` and `then` belong to a policy definition's `policyRule`;
do not rename it to `azuredeploy.json`, add deployment resources to it or deploy it as infrastructure.

Treat the ACP as an additional destination compatibility constraint, not a replacement for FBC policy.
Use only the intersection of both policies and preserve stronger security requirements.
Neither this instruction nor a hack request authorizes changing either policy, assigning policies,
creating exemptions, broadening roles or deploying resources.
Report incompatible requirements without silently substituting services or weakening security.

The supplied rule does not include its definition mode, assignment scope, enforcement settings or other
effective policies. Confirm those with the Skillable operator before claiming destination compatibility;
the file alone does not prove which requests Azure will evaluate or allow.

## Resource-group contract

For most resource branches, the ACP requires the resource ID to contain one of these group segments:

```text
/resourceGroups/Solution_Group/
/resourceGroups/Starter_Group01/
/resourceGroups/Starter_Group02/
/resourceGroups/Starter_Group03/
/resourceGroups/Starter_Group04/
/resourceGroups/Starter_Group05/
```

- Confirm the operator's mapping of reference mode to `Solution_Group` and learner mode to a selected
  `Starter_Group01` through `Starter_Group05`; do not infer that the mapping has been configured.
- Target one existing Skillable-provided group per deployment. Keep the existing resource-group ARM schema
  and derive unique resource names from the destination group; never hard-code subscription or tenant IDs.
- Do not create the groups, deploy across groups or include subscription-scoped setup in the delivery template.
  The ACP's separate allowance for these six group names is not FBC authorization to create them.
- Do not substitute project-slug group names, `Starter_Group1`, `Starter_Group06` or event team-group names.
  A rollout needing more groups in the same subscription is blocked under this profile; isolated subscriptions
  can reuse the permitted names only after the actual Skillable profile and rollout scope are confirmed.
- Require the deployment wrapper and operator runbook to reject an incompatible destination before deployment.
  Do not assume the current packaging helper already enforces the ACP's group-name checks.

## ACP constraints to check

The following is a review aid for the supplied file, not a second editable allowlist.
Read the actual rule on every new authoring task and report missing or changed source evidence.

| Resource branch | Constraints in the supplied ACP |
| --- | --- |
| Cognitive Services account | `Microsoft.CognitiveServices/accounts`, `AIServices`, `S0`, non-`global` location |
| Model deployment | `GlobalStandard`; exact model-name/capacity pairs below |
| Foundry project | `Microsoft.CognitiveServices/accounts/projects` in a permitted group |
| App Service plan | `B1` or `P0v4`, capacity at most 1; `FC1`, capacity absent or at most 1 |
| Web/Function site | `Microsoft.Web/sites`, non-`global` location |
| Log Analytics, Key Vault, Storage | Listed parent types, non-`global` location |
| Event Grid topic | `Microsoft.EventGrid/topics`, non-`global` location |
| Container Apps | Listed environment, app and job types, non-`global` location |
| Service Bus namespace | `Basic` or `Standard`, non-`global` location |
| Cosmos DB account | `GlobalDocumentDB`, non-`global` location |
| AI Search | `basic` or `standard`, non-`global` location |
| Automation account | `Basic`, non-`global` location |
| Container Registry | `Basic` or `Standard`, non-`global` location |
| Communication and Email services | Listed parent types; domain resource name must be `AzureManagedDomain` |

These branches also require a permitted group, including model deployments and plans.
Do not impose a blanket non-`global` rule on branches that do not contain that condition;
in particular, preserve supported Communication Services metadata locations.
The FBC-approved workload region remains independently required.

The ACP permits these model names with the following `sku.capacity` ceilings:

| Model name | Maximum ACP capacity |
| --- | --- |
| `gpt-5.1` | 100 |
| `gpt-5` | 100 |
| `gpt-5-mini` | 50 |
| `gpt-5.4-mini` | 50 |
| `text-embedding-3-small` | 10 |
| `gpt-4.1-mini` | 50 |

These are capacity units, not TPM. They do not approve model versions, reserve quota or establish regional availability.
Apply FBC's exact-version, SKU, verified capacity-to-TPM conversion and TPM limits as well.
Do not infer that a model allowed by only one policy is usable.

The ACP's final group-scoped type list separately names supporting and child resources.
Check every exact type against that list and FBC policy, including identities, connections, capability hosts,
Storage children, service data resources, monitoring, Logic Apps and inline deployments.
Parent permission never implies permission for every child, extension or provider-created dependency.

The separate `Microsoft.Authorization/*` branch names role assignments, policy definitions,
policy set definitions, policy assignments and exemptions without the group condition.
This only excludes those named types from this rule's deny condition; it grants no RBAC permission
and is not authorization to ship policy administration or unrestricted role assignments.

## Known differences that must remain visible

- The ACP permits `B1` and `P0v4` plans and generic sites; FBC denies dedicated web apps and those plans.
  Only FBC-compliant FC1 function apps are candidates, with the remaining Functions constraints preserved.
- The ACP lists `gpt-5.1` and `gpt-5.4-mini`; they are not additions to the FBC model allowlist.
  Conversely, the supplied ACP does not list `gpt-4.1`.
- The ACP's 100-unit ceiling for some models does not override FBC's 50,000-TPM maximum
  or its unresolved exact-version and conversion requirements.
- A non-`global` location is not permission to use any Azure region.
  Retain FBC's approved workload region and verify current target availability and quota separately.
- Broad ACP parent allowances do not replace FBC's tighter settings: storage SKU/count/TLS,
  Container Apps compute/replicas, Search replicas/partitions, Cosmos mode/throughput,
  vault security, monitoring retention/caps, registry authentication and least-privilege roles.
- ACP-listed supporting types such as Storage tables, Key Vault keys, alert action groups,
  Service Bus authorization rules, Cosmos throughput settings and policy administration
  are not automatically permitted by FBC.

If a required dependency is outside the intersection, record its exact type, scope and conflicting requirement
as a package blocker. Do not edit the source ACP or central policy to make a package pass.

## ARM authoring and package requirements

Preserve the complete [delivery contract][delivery-contract]: one self-contained `azuredeploy.json`,
learner/reference modes with learner default, portable parameter examples and all required payloads in the private ZIP.
The ACP describes permitted requests; it is not a resource inventory to provision in full.

- Derive resources from the approved sanitized reference and minimum starter, not from ACP branches.
- Review both modes, every parameter choice, inline nested template, child and extension resource,
  dependency, identity/role assignment, initialization script and service-created infrastructure.
- Keep mode conditions consistent across parents, children, outputs and initialization.
  An inactive condition does not exempt forbidden infrastructure from FBC's packaging checks.
- Do not fetch external templates or provision hidden resources from scripts.
  Keep the source ACP as an authoring reference, not a policy-installation payload.
- Preserve managed identity, private-access requirements and explicit failures.
  If a required private endpoint, network or deployment-script resource is not permitted, stop the affected path;
  do not enable public access or shared keys as a workaround.

## Validation and operator handoff

Run the existing resource-policy, delivery build/validate and Skillable package checks documented in the
[delivery contract][delivery-contract]. These local checks enforce the repository policy and packaging structure;
they do not evaluate this supplied ACP or prove its Azure assignment, aliases, permissions or effective enforcement.

Include a compatibility review in the private delivery `README.md` covering:

- The ACP source filename and reviewed revision or digest, FBC policy reference and any unresolved differences.
- The actual operator-confirmed group mapping and resource matrix for each mode.
- Each resource's exact ARM type, applicable ACP branch, SKU/capacity and applicable FBC constraints.
- Supporting-script and provider-created dependencies, including permission and scope requirements.
- Local commands with observed results; pending Azure validation, what-if, Studio import and runtime checks.

Run destination validation and what-if for both modes only within separately authorized cloud scope,
using the same template and each mode's matching parameter example in its mapped group.
Real Studio launch/runtime tests remain pending until authorized and observed; local packaging is not deployment proof.

On `RequestDisallowedByPolicy`, retain the failing resource/type and returned policy identifiers in private
diagnostic evidence, report the exact incompatibility and stop the affected operation.
Never disable enforcement, create an exemption, broaden permissions or silently omit a required resource.
Keep subscription/tenant IDs, resolved endpoints, credentials and operational receipts out of distributable content.

## Microsoft references

- [Azure Policy definition structure and evaluation modes][policy-structure]
- [Azure Policy deny effect][deny-effect]

[resource-policy]: ../skills/hack-builder-workflow/references/allowed-azure-resources.md
[delivery-contract]: ../skills/skillable-lod-authoring/references/skillable-deployment-package.md
[policy-structure]: https://learn.microsoft.com/azure/governance/policy/concepts/definition-structure-basics
[deny-effect]: https://learn.microsoft.com/azure/governance/policy/concepts/effect-deny
