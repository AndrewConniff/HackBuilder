# Skillable repository delivery

## Deliverable

After explicit reference approval, author and validate a public GitHub-ready
repository under `packages/Skillable Repository/`:

```text
Skillable Repository/
  README.md
  Challenger Assets/
    README.md
    Deploy.ps1
    Initialize.ps1
    azuredeploy.json
    deployment-manifest.json
    ... required challenger assets ...
  Coach Assets/
    README.md
    Deploy.ps1
    Initialize.ps1
    azuredeploy.json
    deployment-manifest.json
    ... required coach assets ...
  Challenger Instructions/
    ... challenger Skillable instruction root ...
  Coach Instructions/
    ... coach Skillable instruction root and guide ...
```

Both deployment folders are self-contained and independent. Include all scripts,
applications, fixtures, data and other files required by their confirmed
provisioning inventories. Add other requested files when appropriate.
The challenger folder provides the starter and necessary support applications;
it must not complete assigned agent-building exercises. The coach folder
provides the complete sanitized solution. Do not copy deployment state.

The user explicitly accepted public coach materials. **Everything in this
repository is publicly accessible**, including the coach solution and guide.
Skillable may present the appropriate folder to each audience, but this does not
make the other folder private. Never publish credentials, keys, real endpoints,
tenant/subscription IDs, customer data or private operational evidence.

## Challenger and coach instructions

The source roots remain `packages/hack/` and `packages/coach-guide/`. Assemble
them into the two instruction folders with `scripts/skillable_delivery.py`.
There are four challenge Markdown pages: three core pages and one optional
bonus page containing separately identified Bonus 1 and Bonus 2. The core
scenario is complete after the third page. The full event fits three hours.

The coach guide maps each challenge to the observable work each team must
complete before moving on, including fallback guidance. Mark both bonus steps
optional. The guide and solution are publicly readable; do not describe them as
private or promise that challengers cannot find them.

## Deployment contract

Read the [resource restrictions][policy], [Skillable ACP guidance][arm] and
confirmed audience provisioning inventory before authoring.
Use the [learner and coach provisioning inventory](
../../hack-builder-workflow/SKILL.md#learner-and-coach-provisioning-inventory).
Each audience has one self-contained resource-group `azuredeploy.json`; the two
templates are independent, not modes of a shared template. Inline nested ARM
templates are allowed; external template links are not. Check every resource,
including conditional resources, against the selected policy and supplied ACP.
Never silently weaken identity or security controls to make a deployment pass.

Copy [the deployment wrapper][wrapper] as each audience's `Deploy.ps1`.
It requires an explicit `-SubscriptionId` and `-ResourceGroup`, with no defaults,
uses that subscription on every Azure CLI call, checks the ACP's permitted group
names and runs the adjacent `Initialize.ps1` after a successful deployment.
It does not sign in, change the default subscription or create resource groups.
Any static `azuredeploy.parameters.json` must contain no secure values.
Supply every ARM parameter without a default in that file; a template needing a
secure pre-deployment value cannot pass this contract.

Author an audience-specific, idempotent `Initialize.ps1` with those same required
destination parameters. It must deploy or publish the required application,
load data, configure connections and run readiness checks. Use managed identity
and least-privilege RBAC wherever supported. When an approved policy and design
require a key, retrieve it at runtime with the scoped identity and pass it
securely to the intended service; do not print it or persist it in the repository,
deployment outputs or logs. Surface native-command and initialization failures.
If a needed secure pre-deployment input or unsupported dependency cannot be
handled safely by this wrapper, stop and report the exact blocker rather than
claiming the deployment is complete.

Each asset folder has a `deployment-manifest.json` listing every file in that
folder except the manifest itself:

```json
{
  "schemaVersion": 1,
  "audience": "challenger",
  "requiredFiles": ["README.md", "Deploy.ps1", "Initialize.ps1", "azuredeploy.json"]
}
```

Use `coach` for the coach folder and list actual relative file paths, including
all payloads and parameter files. README files explain prerequisites, the exact
target, required permissions, setup and recovery, expected starting state and
how to run and verify the scripts. Document pending live checks honestly.

## Build and validate

Author the two asset folders and repository README before assembling instructions:

```powershell
python scripts\skillable_delivery.py build generated-scenarios\{project}
python scripts\skillable_delivery.py validate generated-scenarios\{project}
python .github\skills\skillable-lod-authoring\scripts\validate_skillable_package.py `
  generated-scenarios\{project}\packages --industry <industry-slug>
```

The builder creates missing instruction folders and checks existing ones against
their sources. It will not overwrite a changed instruction folder; reconcile it
explicitly and rebuild. The validator checks the required layout, manifests,
wrapper, template scope and resource policy. It cannot prove an initializer
actually publishes applications, retrieves keys safely, populates data or works
in Skillable. Test each audience's scripts, failure paths and complete inventory
locally with mocks; run real fresh-group deployments and acceptance tests only
with separate Azure authorization. Record actual test commands and results.
Use `skillable-arm-learner`, `skillable-arm-reference` and `skillable-delivery`
as the existing receipt check names for challenger ARM, coach ARM and repository
validation respectively.

## GitHub destination and publication

After local validation, ask the user whether to **create a new public
repository** (recommended) or **reuse an existing public repository**. Ask for
the exact GitHub owner, repository name and destination branch. Never guess.
Do not create a repository or push merely because package authoring was approved.

When reusing a repository, warn prominently that the destination will be
overwritten and existing files may be replaced or deleted. Inspect the target
branch and present the exact additions, replacements and deletions. Recommend a
new repository, and obtain explicit confirmation of that exact repository,
branch and replacement scope before changing it. Preserve files outside the
confirmed replacement scope. A private repository must not be made public
without separate explicit visibility-change consent. If the branch changed
since review, stop and review again. Never force-push or bypass branch protection.

Review the entire repository, including coach content and packaged payloads,
for secrets and private information before public publication. Local static
checks do not replace this review or GitHub secret scanning. Use `gh` and an
isolated working directory, not the FBC Builder worktree's staged changes.
Report the published URL and actual checks. Publication does not authorize an
Azure deployment, event rollout or Skillable Studio configuration.

[policy]: ../../hack-builder-workflow/references/allowed-azure-resources.md
[arm]: ../../../instructions/skillable-arm.instructions.md
[wrapper]: ../assets/deploy-skillable.template.ps1
