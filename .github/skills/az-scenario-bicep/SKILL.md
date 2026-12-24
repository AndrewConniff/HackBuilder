---
name: az-scenario-bicep
description: >
  Use when planning or generating governance-aware AVM-first Bicep, azd wiring,
  identity/RBAC, policy checks or local infrastructure validation for a reference.
  The scenario orchestrator implements directly; deployment is a separate skill.
---

# Reference infrastructure

Enforce the [mandatory resource policy](../hack-builder-workflow/references/allowed-azure-resources.md)
across the entire compiled resource set, including AVM dependencies and child resources.
Run `python scripts\resource_policy.py <compiled-template.json>` after build and before deployment/review.
No prompt exception, safe parameter default or older example overrides the policy.

Complete and report architecture and both design diagrams before creating or changing infrastructure.
Inspect existing implementation read-only where needed; reconcile material design changes before implementing them.

1. Read requirements, architecture, region evidence, Bicep/Foundry instructions,
   consolidated patterns and the applicable artifact templates.
1. Discover governance only within authorized Azure scope. Verify current AVM
   module metadata, schemas and versions. Never invent policy/capacity evidence.
1. Persist `04-implementation-plan.md`, then implement `infra/` and `azure.yaml`
   for new references with managed identity, least privilege, secure networking and documented
   parameters/outputs. For an existing ARM-only reference, preserve its actual reviewed ARM deployment
   and use the workflow's `reference-deployment.json` descriptor instead of inventing azd wiring.
   Retain user changes and existing deployed resource names.
1. Wire real project/model/app outputs, runtime fixture installation and hooks.
   For Container Apps, export `AZURE_CONTAINER_REGISTRY_ENDPOINT` from
   `registry.properties.loginServer`; the registry name is not its login endpoint.
   Use `az-webapp-development` directly for application integration.
   Apply [sample application accounts and Azure resource access](
   ../hack-builder-workflow/SKILL.md#sample-application-accounts-and-azure-resource-access).
   Provision separate least-privilege workload managed-identity and deploying-admin RBAC assignments,
   including the data-plane roles needed for complete initialization and acceptance.
   Resolve the deployer's object ID automatically, make assignments idempotent and include them in what-if.
   Implement the complete [deployment-user full scenario access](
   ../hack-builder-workflow/SKILL.md#deployment-user-full-scenario-access) matrix from architecture:
   administrative control-plane roles plus full data-plane roles/service-native grants for every component.
   Reader-only grants are insufficient for components the user must manage; workload roles remain separate.
   Capture non-ARM grants in installation automation and the deployment review, and wire user-credential
   access probes into post-deployment validation. Missing grant authority is an explicit completion blocker.
   Sample local-account setup needs no Entra registration, Graph application write or admin consent.
   Follow the workflow's
   [scenario-owned application identity setup](../hack-builder-workflow/SKILL.md#scenario-owned-application-identity-setup).
   Generate idempotent identity setup/verification and deployment configuration wiring for required registrations.
   Distinguish directory operations from ARM/Bicep what-if; plan their authorization and real ID capture
   without asking the user to supply IDs for objects that this solution is intended to create.
   Treat solution-created IDs, endpoints and installation receipts as deployment outputs, not user inputs.
   Wire their producer/consumer ordering in the azd lifecycle or reviewed ARM installation process:
   authorized identity setup, output capture,
   dependent provisioning/configuration, then real authentication tests. Verify current supported resource
   providers/hooks before choosing the mechanism; ARM Bicep does not automatically manage Graph objects.
   Local-only scaffolding must remain buildable without pre-existing tenant objects.
1. Implement the approved
   [private-workload management access](../hack-builder-workflow/SKILL.md#private-workload-management-access)
   with parameterized management resources, DNS/routing, least-privilege identities and scoped remote access.
   Include the approved human entry path (Bastion/VPN or verified existing connectivity), VM login method,
   browser/CLI tooling and user-scoped resource/data access; a Run Command-only VM is automation, not operator access.
   Wire the actual connected execution host into publishing/initialization/test automation and deployment ordering;
   a jump VM alone does not move local hooks into the VNet. Preserve private-only service settings.
   Include management infrastructure in what-if/cost review; do not add it as an unauthorized deployment repair.
1. During local validation, use `az-azure-diagrams` to check the design diagrams against the implementation.
1. Run `az bicep build` and `az bicep lint` for Bicep sources when tooling is
   available; for an ARM-only reference validate the actual deployment template and initialization scripts.
   Prepare what-if commands/targets; Azure execution needs its own authorization.
   Record exact results and blockers before proceeding.

The [preserved infrastructure procedure](./references/historical-bicep.md)
retains governance and implementation detail. Historical roles, tool declarations
and handoffs are not active instructions. Perform the full procedure yourself;
use `az-azure-deploy` only within the authorized
[workflow phase](../hack-builder-workflow/SKILL.md), never a deployment agent.
