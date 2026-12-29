# Reusable templates

Start with the incoming requirements and applicable restrictions, then reuse the smallest fitting components.
Templates are optional building blocks, not another framework, approval gate or complete reference architecture.
Use the [design library][patterns] to discover evidence-labelled designs and retain successful patterns.

| Template | Reuse |
| --- | --- |
| [.NET business app](dotnet-hack-app/README.md) | Fluent UI cards/icons/navigation, record search/details, login and connected agent |
| [Azure foundation](azure-foundation/README.md) | Policy-checked Bicep/azd storage, identity, registry and RBAC |
| [Foundry invocation](foundry-invocation/README.md) | Real cloud agent HTTP adapter for the .NET app |
| [Synthetic-data loader](synthetic-data-loader/README.md) | Prepare selected JSON/CSV data for app/Blob use |
| [Azure smoke checks](azure-smoke-tests/README.md) | Explicit-target Azure observations, defaulting to plan-only |
| [M365 Office shells](m365-document-shells/README.md) | Generate Word/Excel shells without a full pack build |
| [Foundry diagram layouts](foundry-diagrams/README.md) | Parameterized architecture/runtime request-path sources |

## Reuse contract

1. Apply [FBC Resource Restrictions][azure-policy] for Azure, or [M365 rules][m365-policy] for M365.
   Record fit and conflicts in the scenario's existing requirements/mapping artifact.
1. Copy only fitting files. Replace scenario text, HTML, images, JavaScript/CSS, JSON/data and business actions.
   Follow the [application writing/adaptation contract][app-contract]: clear language, visible errors and
   accessible explanations/tooltips. Do not ship generic template content as a finished scenario.
1. Keep targets, credentials, deployment state, approvals and protected/coach data out of reusable assets.
   Never inherit another scenario's Azure/tenant permissions or success.
1. Run only the changed component's focused checks. Source/build/policy and public synthetic fixtures are local;
   effective managed identity, private data and app-to-agent acceptance run in authorized Azure.
1. Use the existing [purpose-based dependency profiles][dependencies]. Remote builds can avoid local SDK/Docker/Node
   dependencies; they do not prove cloud tests passed or move initialization automatically.

## Evidence

Local baseline checked December 29, 2026: 13 Python component tests and six .NET adapter tests passed.
The actual foundation compiled, linted and passed the reference resource-policy checker.
Data preparation, Office generation and smoke plan-only entry points were also exercised.

The connected Fluent starter was additionally checked December 29, 2026:
17 application tests, six shared adapter tests, three client tests, 39 focused workflow/build/assembly tests
and the portal local-settings export/download exclusion case passed.
The app built/published with its local Fluent assets/notices; desktop/mobile navigation, search/details,
keyboard/pointer help, a touch-enabled help interaction and the explicit missing-agent state were exercised.
Both parameterized diagram layouts were generated and visually inspected.
These are component/UI results, not Azure managed-identity or live Foundry acceptance.

The new kits have local component checks, not retained deployed-scenario proof.
The foundation is partial; the smoke pack cannot certify a complete reference.
No new Azure deployment, native agent run, tenant verification, publication or measured speedup is implied.
After a real scenario succeeds, retain its sanitized design and fitting Bicep in the design library with exact evidence.

From the repository root, using the existing M365 Python environment for the Office test cases:

```powershell
python -m unittest discover -s scripts\tests -p "test_reusable_template_kits.py"
dotnet test "reusable templates\foundry-invocation\tests\Fbc.FoundryInvocation.Tests.csproj"
```

See each kit for its actual prerequisites and commands. Do not require all kits or optional toolchains on every host.

## Assemble selected components

The existing workspace helper now accepts optional `-TemplateComponents`; its default folder/junction behavior
is unchanged. Choose only the components that fit the already policy-mapped scenario.

```powershell
.\scripts\New-AzdScenarioWorkspace.ps1 -ProjectName 'example-business-app' `
  -TemplateComponents app,foundation,data-loader,smoke-tests,diagrams -WhatIf
```

Remove `-WhatIf` only when ready to create the local workspace/copy. For an existing isolated workspace:

```powershell
python scripts\assemble_templates.py --workspace "<scenario-folder>" `
  --components app foundation data-loader smoke-tests diagrams --plan
python scripts\assemble_templates.py --workspace "<scenario-folder>" `
  --components app foundation --deployment-outputs "<saved-outputs.json>"
```

Without `--plan`, the workspace must already exist. Every target is checked before writes; existing files,
including an earlier `template-assembly.json`, are never replaced. Adapt existing copies directly rather than
re-running assembly over work. A conflicting selection or partial agent settings is an error, not a reset.
The helper uses Python's standard library only. It never installs dependencies, calls Azure or executes a stage.

Saved output JSON can be flat azd key/value JSON or ARM output objects containing `value`.
Only `AZURE_CLIENT_ID`, the three `APP_*_BLOB_URI` settings, `APP_PUBLIC_URL`, `APP_DISPLAY_NAME`,
the agent setting pair and `AZURE_STORAGE_BLOB_ENDPOINT` are consumed.
The Blob endpoint maps the foundation's three containers to `accounts.json`, `keys.xml` and
`scenario.json`; it does not create blobs. Other outputs, especially secrets, are never copied.
Optional agent connectivity uses `APP_FOUNDRY_PROJECT_ENDPOINT` plus `APP_FOUNDRY_AGENT_NAME`.
Missing hosted settings remain listed in the small assembly summary; no deployment/readiness success is claimed.
The local settings file is excluded from Git, build uploads, publish, portal downloads/exports and subsequent source copies.
The source foundation still intentionally omits the app host, Foundry/model/agent and complete azd service wiring:
the scenario's owners must finish those from the actual approved design.

This removes repetitive copying/config wiring, not the existing policy mapping, deployment authorization,
live acceptance, suitability or publication decisions. Curate useful improvements into the existing
design pattern after a genuinely successful run; do not archive every assembled workspace in the library.

[patterns]: ../Design%20Patterns/README.md
[azure-policy]: ../.github/skills/hack-builder-workflow/references/allowed-azure-resources.md
[m365-policy]: ../.github/skills/copilot-agent-challenge-builder/SKILL.md
[app-contract]: ../.github/skills/az-webapp-development/SKILL.md#template-adaptation-and-quality-check-contract
[dependencies]: ../PREREQUISITES.md
