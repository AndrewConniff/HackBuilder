# Design Patterns

Reusable designs and implementation components for the simplest solution that meets the incoming brief.
Check the applicable restrictions first, then reuse fitting components instead of rebuilding them.

## Scenario types

| Type | Library | Restrictions |
| --- | --- | --- |
| FBC Foundry | [Designs and Bicep](FBC%20Foundry/README.md) | [FBC Resource Restrictions][azure-policy] |
| M365 | [Experience patterns](M365/README.md) | [M365 platform and delivery rules][m365-policy] |

Each new scenario-type folder must identify its canonical policy, delivery constraints and evidence status.
Link to those sources; do not copy the restrictions into a second policy or infer permission from an old design.
The Azure policy is not an M365 capability or licensing policy.

## Use a pattern

1. Map the incoming requirements to the applicable restrictions before choosing infrastructure.
   Record the smallest fitting option and any incompatible requirement in the existing requirements/mapping note.
1. Browse the relevant type folder and existing scenario catalog. Prefer outcome, data and access fit over industry.
   Reuse only the necessary design/code/Bicep components. Record the source, reused files and required differences.
   A missing match is not a blocker and does not justify a framework or extra services.
1. Carry the fit assessment forward into design; refine it rather than repeating discovery at every phase.
   Complete fresh target design, policy checks and authorized Azure or M365 acceptance where applicable.

The repeatable fast path is: policy fit, select a pattern, record only the required differences, adapt,
run focused checks, then retain useful validated improvements. Reuse unchanged component evidence when it still
matches; do not repeat broad discovery or rebuild fitting components. This does not transfer runtime proof
to a new destination or remove its required acceptance.

Component reuse does not silently select a whole source scenario. Explicit whole-scenario adaptations still use
the [existing catalog/adaptation workflow][reuse]. This library is not a second portal catalog or scheduler.
Keep source scenarios read-only. Never inherit credentials, targets, environments, permissions, approvals or success.

## Save a successful pattern

After successful scenario validation, retain a small, sanitized design and reusable implementation here.
Use a descriptive folder under its scenario type; store reusable Bicep under that pattern's `infra/`.
Preserve the original scenario and evidence unchanged. This housekeeping is not another completion/approval gate.
Respect repository write permissions; a library update must not hold up an otherwise completed scenario.

Review the reused pattern and relevant components after each successfully validated run, not the whole library.
Update an existing entry when the run contributes a reusable improvement or materially useful verification evidence.
If nothing reusable changed, note "reused unchanged" in the existing scenario completion summary;
no library write or new folder is needed.

Keep aggregation curated:

- Add a new pattern only for a materially different workflow, architecture, data flow or access requirement.
  New company names, industries, wording or datasets alone do not justify another pattern.
- Keep shared app, adapter and loader code in their canonical templates; link instead of copying them into each pattern.
- Retain only the small portable design and fitting implementation pieces, with concise source/evidence references.
  Do not archive every run, full generated workspace, transcript, log or failed intermediate design here.
- Correct the existing pattern when a verified fix applies; preserve its provenance and evidence limitations.
  Do not promote an unverified repair or failed run as a successful design.
- Use the existing scenario summary and library indexes. Add no separate curation workflow, report, scan or approval gate.

Each pattern's README must record:

- Business outcome, primary workflow and when not to use it.
- Canonical policy links, resource types/SKUs/caps/ownership and the date of the last policy review.
- Source scenario and exact source revision or file hashes; list reusable files and their dependencies.
- Evidence status, verification date, evidence location, exact checks and known limitations.
- Required scenario-specific changes, build environment, deployment dependencies and remaining Azure/tenant checks.

Use explicit evidence labels:

- **Candidate:** design or starter only; not verified.
- **Locally tested component:** named local checks passed; no deployed-scenario claim.
- **Runtime verified:** retained execution evidence proves the named source version's required behavior.
- **Historically attested:** an actual user reported success, but independent runtime evidence is unavailable.
  Keep the attestation limitation visible; do not label it runtime verified.

A catalog entry, successful compilation or generated validation JSON alone does not establish runtime success.
Old runtime success does not establish current policy compliance or success in a new destination.
Recheck only affected evidence when inputs change; do not deploy an old reference merely to browse it.

Store portable designs, code and Bicep, not `.azure` directories, parameter files with deployment targets,
credentials/access guides, approval records, protected datasets, answer keys or private coach material.
Reference retained evidence without copying its sensitive contents into the library.

## Reusable templates and next extensions

The [template index][templates] supplies a partial policy-checked Bicep/azd foundation, a real Foundry
invocation adapter, selected synthetic-data preparation, a small Azure smoke pack and M365 Word/Excel shells.
These are locally tested components, not successful full scenario designs.

Apply the [reusable support and creation contract][creation] for Azure work.
Extend the existing Azure foundation, not another framework: Storage JSON/CSV, the shared authenticated viewer,
workspace monitoring, managed identities and scoped RBAC; Key Vault only for genuine secrets.
Use one conductor Creation review and authorized cloud build or reviewed unchanged image reuse,
then verify deployed behavior. Local scenario tests are not gates.
Retain full designs/Bicep only from qualifying Azure executions and use the [portable dependency contract][portable].

The reusable .NET business app already supplies JSON display, demo login and private access-guide generation.
Do not rebuild those features or add every proposed component to every scenario.
These are reuse priorities, not authorization to create cloud resources or resume a stopped run.

[azure-policy]: ../.github/skills/hack-builder-workflow/references/allowed-azure-resources.md
[m365-policy]: ../.github/skills/copilot-agent-challenge-builder/SKILL.md
[reuse]: ../.github/skills/hack-builder-workflow/SKILL.md#reusable-scenario-catalog
[remote-build]: ../reusable%20templates/dotnet-hack-app/README.md#cloud-image-build
[portable]: ../PREREQUISITES.md#portable-per-scenario-deployment-contract
[templates]: ../reusable%20templates/README.md
[creation]: ../.github/skills/hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract
