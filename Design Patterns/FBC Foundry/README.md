# FBC Foundry design patterns

Consult this folder before designing a new Foundry scenario or writing infrastructure.
Follow the [library reuse/evidence contract](../README.md).

## Applicable restrictions

- [Canonical FBC Resource Restrictions][policy]: the Skillable resource, SKU, cap and ownership limits.
- [Machine-readable constraints][constraints] and [existing policy checker][checker].
- [Skillable delivery requirements][delivery]: portable challenger/coach assets and audience boundaries.

The selected `fbc` profile applies to the reference and all delivery audiences.
Use the current canonical policy, not resource choices copied from a previous successful deployment.
Unlisted supporting services or unresolved limits block the affected design.

Map each required capability to its smallest permitted service/configuration before architecture.
Record the requirement, policy clause, ownership, fit and any unresolved conflict in existing requirements.
Architecture refines those same rows with exact resources and dependencies; do not create another report or gate.

## Available assets

| Asset | Reuse | Evidence status |
| --- | --- | --- |
| [.NET business app][app] | Fluent cards/icons/navigation, records, login and connected agent | Locally tested component |
| [Foundation Bicep/azd][foundation] | Common Storage/viewer/monitoring/identity support | Local evidence only |
| [Foundry adapter][invocation] | Real agent request path and explicit errors | Locally tested component |
| [Fixture loader][loader] | Selected JSON/CSV preparation, with Azure upload guidance | Locally tested component |
| [Small Azure smoke pack][smoke] | Exact-target checks; plan-only by default | Locally tested component |
| [Foundry diagram sources][diagrams] | Parameterized architecture/runtime request-path layouts | Locally rendered design presets |
| [Selected-component assembly][assembly] | Source-only copy and saved-output app configuration | Locally tested helper |
| Complete successful scenario designs | None curated yet | No qualifying retained runtime evidence found |
| Reusable successful Bicep | Add beneath each verified pattern's `infra/` | None curated yet |

The application is a component, not a deployed Foundry solution. Adapt its connected real agent action
to the scenario's actual workflow, installed agent and supplied data.
Replace its example HTML/text/images, JavaScript/CSS and data with the incoming scenario.
Use clear language and accessible tooltips; follow the [application adaptation contract][app-contract].
Do not duplicate the canonical application template in this folder.

Existing catalog descriptions include resources that the current policy does not permit.
Do not promote those descriptions, or the stopped `andrew-test-input` run, as successful reusable designs.
Populate this library with sanitized designs and Bicep when actual qualifying evidence is retained.

## Smallest Azure implementation

Start with basic Foundry setup and one useful agent path; add services only for required business behavior.
Use policy-permitted app hosting only when a business app is needed.
Private Blob containers, disabled anonymous access, TLS and managed identity/RBAC can protect synthetic data
without requiring a private endpoint or a local Azure emulator.
Key Vault is for genuine secrets, not the transport between an app and Blob.
Preserve an explicit private-network requirement; report a policy conflict instead of weakening it.

The policy's [separate author-validation networking capability][author-networking] is not a delivery pattern,
a default prerequisite or permission to create management VMs/Bastion/VPNs.
Never copy author-only infrastructure into learner or coach delivery assets.

Apply the [reusable support and creation contract][creation].
Use Storage JSON/CSV, the shared authenticated viewer and workspace App Insights/Log Analytics with scoped RBAC.
Coach/reference mainly adds the Foundry model/project/agent configuration; learners get common support and
a Foundry account and create their own projects/agents.
Keep one conductor Creation review of schema/architecture/policy and wiring; no local scenario-test gates.
Build once on the authorized cloud path or reuse a reviewed unchanged image. Do not recreate Azure locally.
Verify deployed managed identity, authorized data access and expected
denials in Azure after the applicable authorization and deployment.
Record unrun cloud checks as deferred, never passed; reuse unchanged evidence within its actual scope.
Record template/image versions and only the selected host's dependencies; every new destination needs live smoke.

[policy]: ../../.github/skills/hack-builder-workflow/references/allowed-azure-resources.md
[constraints]: ../../.github/skills/hack-builder-workflow/assets/allowed-azure-resources.json
[checker]: ../../scripts/resource_policy.py
[delivery]: ../../.github/skills/skillable-lod-authoring/references/skillable-deployment-package.md
[app]: ../../reusable%20templates/dotnet-hack-app/README.md
[foundation]: ../../reusable%20templates/azure-foundation/README.md
[invocation]: ../../reusable%20templates/foundry-invocation/README.md
[loader]: ../../reusable%20templates/synthetic-data-loader/README.md
[smoke]: ../../reusable%20templates/azure-smoke-tests/README.md
[diagrams]: ../../reusable%20templates/foundry-diagrams/README.md
[assembly]: ../../reusable%20templates/README.md#assemble-selected-components
[app-contract]: ../../.github/skills/az-webapp-development/SKILL.md#template-adaptation-and-quality-check-contract
[author-networking]: ../../.github/skills/hack-builder-workflow/references/allowed-azure-resources.md
[creation]: ../../.github/skills/hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract
