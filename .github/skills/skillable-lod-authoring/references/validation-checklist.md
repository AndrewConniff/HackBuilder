# Skillable package validation checklist

## Structure

- [ ] Challenger and coach instruction roots are separate and both are public in the final repository.
- [ ] Both roots contain `README.md`, `index.md`, `_config.yml`, `_build.yml`,
      `resources.md`, and `Allfiles/README.md`.
- [ ] Both roots use the same canonical `Instructions/<industry-slug>/` path.
- [ ] Exactly four challenger pages use prefixes `00-` through `03-`.
- [ ] Each filename prefix matches its visible H1 challenge number, 0 through 3.
- [ ] The coach root contains the same four files plus `99-finale.md`.
- [ ] The first three pages complete the core; the fourth contains two optional bonus steps.
- [ ] No learner Finale page exists.
- [ ] The scenario root contains exactly one case-sensitive `nextsteps.MD`.

## Frontmatter

- [ ] Every instruction page starts with valid `lab` YAML frontmatter.
- [ ] Every page has a title, module, description, duration, level, and `islab`.
- [ ] Module title and industry are consistent across all challenge pages.
- [ ] Finale sets `audience: coach` and `isfinale: true`.
- [ ] No unresolved template token remains in publishable content.

## Challenge quality

- [ ] The four page durations total 150 minutes.
- [ ] Every challenge uses the same scenario.
- [ ] Industry, any supplied `businessUnits`, personas, app/data and learner/coach evidence
      match the approved scope; Generic has no unit targeting.
- [ ] Headings, prose and navigation have no decorative emoji; functional
      badges, Markdown checkboxes and alert callouts are preserved.
- [ ] Challenge 0 establishes identity, access, and a model request.
- [ ] Challenge 1 reaches the minimal viable agent.
- [ ] Challenge 2 completes the core scenario.
- [ ] Challenge 3 offers optional tool and hardening increments.
- [ ] Every page identifies its checkpoint, retained behavior, regression test,
      evidence, hints, and fallback.
- [ ] Portal and SDK paths use current, verified product behavior.

## Finale

- [ ] Finale contains one section for every challenge number and exact title.
- [ ] Every challenge section includes all required coach-note labels and team completion checks.
- [ ] Finale includes wrap-up, handoff, and cleanup guidance.
- [ ] Finale is excluded from parity comparison only because it is coach-only.
- [ ] Finale is included in the public repository and coach Skillable page validation.

## Supporting artifacts and next steps

- [ ] `nextsteps.MD` contains every required section in template order.
- [ ] Every inventory row has one matching, uniquely numbered `ART-NNN`
      detailed specification.
- [ ] Every entry names exact files, package destinations, challenge use,
      format, schema or structure, size, synthetic content, and Azure target.
- [ ] Every entry defines creation, installation, identity, local validation,
      Azure validation, acceptance, owner, priority, classification, and status.
- [ ] Every `deployment-critical` entry is `packaged` before deployment handoff.
- [ ] Every destination listed for a packaged artifact exists.
- [ ] `release-enrichment` is used only for work that no required challenge or
      deployed acceptance path needs.
- [ ] Learner-safe payloads appear byte for byte in both `Allfiles/` trees.
- [ ] Private or deployable-only artifacts are absent from the public learner
      root.
- [ ] `nextsteps.MD` has no unresolved token, credentials, endpoint values,
      UUID-like identifiers, customer data, personal data, or local paths.

## Safety and publishing

- [ ] Learner pages contain no coach answers or completed implementation.
- [ ] Neither root contains secrets, credentials, tenant details, subscription
      IDs, deployed endpoints, customer data, or local paths.
- [ ] Any included screenshots are current, sanitized and use meaningful alt text; representative workflow evidence
      does not require every Azure blade.
- [ ] External links are descriptive and verified.
- [ ] Internal links resolve with exact path capitalization.
- [ ] Coach challenge pages follow `assets/coach-page.template.md` and are not
      copies of the learner pages.
- [ ] Learner media is byte-for-byte identical in the coach root.
- [ ] Learner and coach `Allfiles/` payloads are byte-for-byte identical.
- [ ] A repository license is copied only when its use is approved.
- [ ] No progress-tracking or challenge-checklist application was introduced.

## Deployment and publication

Local package validation completes authoring without event deployment.
The deployment checks below apply only after a separate explicit rollout request.

### Final Skillable repository

- [ ] `packages/Skillable Repository/` contains the four audience asset and instruction folders.
- [ ] Each asset folder contains its own resource-group ARM template with inline modules only.
- [ ] Each `Deploy.ps1` requires an explicit subscription ID and resource group without defaults.
- [ ] Each `Initialize.ps1` installs and checks its audience's required applications and data.
- [ ] Challenger and coach starting environments match the confirmed provisioning inventory and current policy.
- [ ] Required support apps/data/setup are provided, or have explicit learner tasks, instructions, time and fallback.
- [ ] Provided support apps and data paths work without falsely reporting incomplete agent exercises as complete.
- [ ] Challenger assets omit completed assigned agent exercises and coach credentials.
- [ ] Coach assets include the sanitized full solution, dependencies, configuration and RBAC.
- [ ] Static wrapper/initializer review covers complete inventory, ordering, failures and publish sanitization.
      No mandatory local mocked/unit/integration/client/UI scenario-test gates or separate lint receipts.
- [ ] Each audience manifest lists all of its deployment dependencies.
- [ ] Both instruction folders match their source roots byte for byte.
- [ ] Challenger instructions include all four pages with no coach guide.
- [ ] Coach instructions include the Finale, solution overview and deployment guide.
- [ ] README explains Studio import, explicit target inputs, asset placement, setup order and permissions.
- [ ] Coach content is described as publicly accessible; no credentials or private evidence are published.
- [ ] The destination choice and any existing-repository overwrite scope have explicit user confirmation.
- [ ] `skillable-arm-learner`, `skillable-arm-reference` and `skillable-delivery` have real passing command evidence.
- [ ] `coach-bicep-build`, `participant-bicep-build`, `package-boundaries`, `skillable` and `release-archives`
      complete the eight required command checks with actual execution evidence.
- [ ] Local-only checks are not represented as a successful Skillable Studio deployment.

### Separately authorized rollout

- [ ] Seed and installation scripts are idempotent and wired to the correct
      `azd` lifecycle hook.
- [ ] Package validation succeeds before Azure preflight.
- [ ] `azd up` is attempted for the coach and every participant manifest entry.
- [ ] Deployment executes every required artifact load or installation step.
- [ ] Azure counts, representative queries, negative cases, and application
      acceptance checks match `nextsteps.MD`.
- [ ] Successful deployment-critical entries are updated to `azure-verified`.
- [ ] Package and deployment evidence is attached to the GitHub pull request.
- [ ] Planned follow-up work was not used to bypass deployment testing.
- [ ] For Skillable delivery, both audiences pass fresh-group acceptance and concurrent lab naming-isolation checks.
- [ ] Each lab renders its intended instruction folder with working media/download links.
- [ ] GitHub visibility is not misrepresented: the public coach folder remains accessible to everyone.

## Automated check

Run from the repository root:

```powershell
python .github/skills/skillable-lod-authoring/scripts/validate_skillable_package.py `
  generated-scenarios/<project>/packages `
  --industry <industry-slug>
```

A nonzero exit code blocks normal publishing and package deployment handoff.
For explicitly requested publication testing of an already existing repository,
follow the separate [test-only publication exception](
skillable-deployment-package.md#test-only-publication-of-an-existing-repository).
It does not authorize composition or deployment, waive resource policy or security,
or turn failed checks into a passing package receipt.
