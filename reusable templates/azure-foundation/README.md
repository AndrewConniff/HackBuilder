# Azure foundation component

A partial, reusable Bicep/azd foundation, not a complete Foundry scenario or a learner deployment.
Reuse only the resources the incoming requirements need. Do not provision optional infrastructure just because
this example includes it.

## Design and restrictions

Follow the [current resource policy][policy] and [design-library contract][library].
This reference component supplies one Standard_LRS Hot StorageV2 account, three private Blob containers,
one user-assigned app identity and one Basic ACR. Shared storage keys, anonymous Blob access, registry admin
credentials and anonymous image pulls are disabled. The app identity gets Blob Reader on scenario data,
Blob Contributor on its separate account/session-key containers, and AcrPull;
the deploying user gets Blob Contributor and AcrPush at the individual resource scopes.

It does not supply Foundry, a model, an agent, an app host, monitoring, app initialization, private networking
or a working scenario. Add only the policy-permitted components required by the approved design.
Private containers are not private-network isolation. Key Vault is not needed to connect Blob clients.
Configure the app's account/session-key containers to match these names; never store private access guides
in the scenario-data container.

Verify the human deployer's existing control-plane administration and role-assignment authority before deployment.
These data roles do not grant them. Reconcile inherited/equivalent assignments before copying the role resources.
Attach the identity and add the policy-permitted identity-attachment and Foundry roles when integrating the host.
Do not grant the workload the human administrator's permissions.

## AVM-first assessment

Public evidence reviewed December 29, 2026: Azure/bicep-registry-modules source revision
`7b4a47f359bdbf8b41889abf59be2aceecd1bce5`, module version families:

| Candidate | Source version family | Conflict with current deny-by-default policy |
| --- | --- | --- |
| [Storage AVM][avm-storage] | 0.33 | Declares locks, diagnostics and private endpoints |
| [Identity AVM][avm-identity] | 0.6 | Declares locks |
| [Registry AVM][avm-registry] | 0.13 | Declares locks and unsupported registry children |

These are source-version observations, not invented published patch-version pins.
The policy counts conditional declarations, so disabling optional features does not resolve these conflicts.
This component uses the documented direct-declaration fallback for already-permitted resources only.
It never changes the policy. Reassess AVM when a compatible version is available.
API schemas checked: Storage 2025-06-01, identity 2024-11-30, registry 2025-11-01 and RBAC 2022-04-01.
The registry API includes explicit legacy registry RBAC mode, matching AcrPull/AcrPush.

## Use

Copy the fitting declarations and azd wiring into the target reference after requirements/design.
Replace the example azd name/template metadata with the destination project's naming convention.
This example is resource-group scoped and assumes an existing, reviewed group. Set the destination azd
environment's subscription and `AZURE_RESOURCE_GROUP`; do not inherit another scenario's environment files.
For a new group, integrate the workflow's bounded subscription wrapper instead of letting a preview create it.
Resolve `AZURE_PRINCIPAL_ID` to the actual deploying human; do not use an automation identity by mistake.

Run local checks from the repository root, writing compilation output outside source:

```powershell
az bicep build --file "reusable templates\azure-foundation\infra\main.bicep" `
  --outfile "$env:TEMP\fbc-foundation-reference.json"
az bicep lint --file "reusable templates\azure-foundation\infra\main.bicep"
python scripts\resource_policy.py "$env:TEMP\fbc-foundation-reference.json" --reference
```

The reference-only `SecurityControl: Ignore` resource tag is intentional. Verify the existing group's tag separately.
Skillable delivery must remove this tag and pass the delivery-mode checker; this file is not a delivery export.
Only after exact-target readiness, what-if and deployment authorization may the integrated reference run
`azd provision`/`azd up`. This example authorizes no commands or source uploads.
Reuse the [test-gated build recipe][build] rather than adding Docker or a new build runner.

## Evidence and dependencies

Locally compile/lint/policy-test this component after changes. No Azure deployment, quota, effective role,
data-plane, image-build/pull or managed-identity runtime result is implied.
The local/portable tools are Python standard library, Azure CLI with Bicep, and azd on the deployment host.
SDK/Node/Docker are not foundation dependencies. See the [purpose-based prerequisites][prerequisites].

[policy]: ../../.github/skills/hack-builder-workflow/references/allowed-azure-resources.md
[library]: ../../Design%20Patterns/README.md
[build]: ../dotnet-hack-app/README.md#cloud-image-build
[prerequisites]: ../../PREREQUISITES.md
[avm-storage]:
  https://github.com/Azure/bicep-registry-modules/tree/7b4a47f/avm/res/storage/storage-account
[avm-identity]:
  https://github.com/Azure/bicep-registry-modules/tree/7b4a47f/avm/res/managed-identity/user-assigned-identity
[avm-registry]:
  https://github.com/Azure/bicep-registry-modules/tree/7b4a47f/avm/res/container-registry/registry
