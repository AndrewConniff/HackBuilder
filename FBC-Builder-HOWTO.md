# FBC Builder: a new user's how-to guide

FBC Builder turns a business idea into a working Microsoft Foundry reference scenario,
then turns that reference into a hack experience **only after you approve its suitability**.
You use a local browser app to describe the idea, follow progress and browse outputs.
You use GitHub Copilot in VS Code to discuss the design, authorize operations and review the working solution.

This is the main user guide, consolidating the former FBC Builder README and HOWTO.
The instructions cover the implementation reviewed on **October 29, 2026**, including catalog suggestions,
source adaptation, brief continuation and the phase-specific portal conversation pane.
The December 27 customization redesign uses one conductor conversation with bounded native specialists.
Historical screenshots below predate it; structural/local tests do not prove actual native invocation,
Azure acceptance or GitHub publication in your VS Code installation.
For engineering handoff, see the [FBCBuilder DEV Guide](FBCBuilder-DEV-Guide.md).

Every hack must stay within the [approved resource and SKU policy](
.github/skills/hack-builder-workflow/references/allowed-azure-resources.md).
A scenario prompt cannot override it. Changing the list requires an explicit request to edit
the FBC agentic solution's policy. Historical screenshots/examples may contain resources no longer allowed.
The policy explains unresolved deployment inputs and the decisions made from the supplied workbook.

The illustrated walkthrough uses screenshots captured on **October 25, 2026**.
The example is `feedback-campaign`, a Media & Communications scenario with human-reviewed engagement decisions.
Its business rules, services, costs and timestamps are examples, not defaults for your project.
The screenshots show successive moments, including an intentional stop for missing authorization;
they are not a claim that every pictured stage was already complete.
These historical captures predate the FBC rebrand and may display the former product name.
The current portal, launcher and instructions use **FBC Builder**; the captured scenario evidence is unchanged.

## In this guide

- [Understand the two-window workflow](#understand-the-two-window-workflow)
- [Plan for Azure wait times](#plan-for-azure-wait-times)
- [Clone the repository and choose your starting route](#clone-the-repository-and-choose-your-starting-route)
- [Prepare your machine and open FBC Builder](#prepare-your-machine-and-open-fbc-builder)
- [Choose manual or online setup](#choose-manual-or-online-setup)
- [Manual tool inventory and official downloads](#manual-tool-inventory-and-official-downloads)
- [Navigate the browser app](#navigate-the-browser-app)
- [Step 1: describe your scenario](#step-1-describe-your-scenario)
- [Reuse an existing scenario without inheriting its deployment][reuse-guide]
- [Step 2: continue in VS Code](#step-2-continue-in-vs-code)
- [Step 3: follow Build & validate](#step-3-follow-build--validate)
- [Use Agent conversation in the portal](#use-agent-conversation-in-the-portal)
- [Step 4: review and authorize Azure work](#step-4-review-and-authorize-azure-work)
- [Step 5: approve the working scenario](#step-5-approve-the-working-scenario)
- [Step 6: create and export the hack](#step-6-create-and-export-the-hack)
- [Find your files and return later](#find-your-files-and-return-later)
- [Troubleshoot common situations](#troubleshoot-common-situations)
- [Share source and protect local work](#share-source-and-protect-local-work)
- [Branding, compatibility and further references](#branding-compatibility-and-further-references)
- [First-run checklist](#first-run-checklist)

## Plan for Azure wait times

Successful provisioning does not mean every Azure portal view, permission cache or telemetry table updates
immediately. FBC Builder continues independent authorized deployment rather than repeatedly redeploying
unchanged infrastructure or asking you to repair configuration manually.
It reports each pending observation, the expected wait, who owns the next check and how you can validate it.
Pending means **not yet validated**, never passed.

| Process | Expected delay | Deployment exception and timed-hack approach |
| --- | --- | --- |
| Container Apps diagnostics | Up to 90 minutes to activate. | Deploy the app; use its output/log stream meanwhile. |
| Log Analytics/App Insights rows | Pipeline/service-dependent minutes. | Validate fresh records later; not a timed milestone. |
| System logs | Until a platform event occurs. | Check after a natural event; silence alone is not failure. |
| Direct Azure RBAC grants | Up to 10 minutes to take effect. | Continue unrelated resources; retry only affected use. |
| Managed-identity group caches | Around 24 hours; changes can take hours. | Avoid this learner path; use reviewed direct grants. |
| New principal replication | Variable, not a universal fixed wait. | Set role `principalType`; sequence identity before grants. |
| Service/model startup | Service/operation-dependent. | Preprovision or overlap work; wait only actual consumers. |
| Grounding/vector indexing | Data/service-dependent asynchronous work. | Preload support data or allow a timed safe checkpoint. |
| DNS propagation/caches | Provider/TTL-dependent. | Preconfigure permitted networking; retain private access. |

These are not guarantees or new permissions. See Microsoft's guidance on [Container Apps migration][wait-aca],
[Azure Monitor ingestion][wait-ingestion], [RBAC and identity caches][wait-rbac], and
[new-principal role assignments][wait-principal].
For service startup, indexing or DNS, the builder must record the selected service's current guidance and
actual producer state rather than assume a generic timeout.

For every selected process, architecture and deployment notes must include the expected wait, affected
dependencies, source, evidence, next-check time, owner and manual check.
Exceptions allow independent deployment, not use of an unavailable model, endpoint, image, principal or dataset.
Wrong configuration, failed provisioning and actual permission/security failures still need repair.
An expected cache delay does not turn a denied request into a successful request.

For a short hack, prefer preprovisioned support setup, independent parallel tasks and fast direct application
feedback. Keep required monitoring enabled, but do not require learners to wait for telemetry ingestion to prove
an agent responded. After approval, learner and coach instructions explain preprovided setup, waits and fallbacks.
Choose a faster policy-permitted equivalent during design if necessary; never silently change approved scope
or weaken authentication, private-data protection or audit requirements.

An example output is:

> Logging is configured, but new records may take up to 90 minutes to become queryable.
> Independent deployment is continuing. After the application runs, validate a fresh marker in
> `ContainerAppConsoleLogs`; check `ContainerAppSystemLogs` after the next natural platform event.
> This validation is pending, not passed.

The builder must declare every architecture-required resource, identity, grant, setting and dependency explicitly.
Managed identity belongs in the initial request wherever the resource schema supports it.
Some resources, including Key Vault vaults and Application Insights components, accept identity-authenticated
access but do not expose an identity property themselves. The builder must not add unsupported fields.
No grant is implied by enabling identity, and no required component is assumed to appear as an undocumented default.

### Foundry parent what-if warning

The reviewed `properties.armFeatures` omission prediction is an unverified warning, not an automatic
deployment blocker. The builder retains the complete preview, explains the uncertainty and proceeds only within
the current approved scope. It does not claim that existing flags are preserved or that legal terms were accepted.
After authorized deployment, it verifies the parent's actual managed identity and direct-child project creation.
Actual provider errors, denied access, resource deletion and security regressions still require repair.
Microsoft documents [false deletion predictions][wait-what-if], but also warns that
[omitted properties can reset][wait-modes]; this exception is not a blanket instruction to ignore what-if.

[wait-aca]: https://learn.microsoft.com/azure/container-apps/migrate-logs-azure-monitor
[wait-ingestion]: https://learn.microsoft.com/azure/azure-monitor/logs/data-ingestion-time
[wait-rbac]: https://learn.microsoft.com/azure/role-based-access-control/troubleshooting
[wait-principal]: https://learn.microsoft.com/azure/role-based-access-control/role-assignments-template
[wait-what-if]: https://learn.microsoft.com/azure/azure-resource-manager/templates/deploy-what-if
[wait-modes]: https://learn.microsoft.com/azure/azure-resource-manager/templates/deployment-modes

## Understand the two-window workflow

Think of the browser as the **brief, dashboard and output viewer**, and VS Code as the **workbench and conversation**.
Keep both available while building.

| Component | What it does | What it does not do |
| --- | --- | --- |
| Local browser app | Saves briefs, opens chats, shows reports/files and exports packages. | Run agents. |
| `az-01-conductor` | Builds, tests and demonstrates the authorized reference in VS Code. | Author an unapproved hack. |
| `HackCreator Agent` | Derives learner/coach materials in VS Code after approval. | Automatically deploy an event. |
| Your Azure environment | Hosts authorized resources and the real Foundry runtime. | Host the local portal. |
| You | Set goals, review decisions and approve scope/suitability. | Coordinate specialist agents. |

One user-facing conductor delegates fixed specialist tasks using reusable repository **skills**:
requirements, architecture, diagrams, infrastructure, application, deployment, validation and composition.
You do not coordinate specialists or open their chats. HackCreator remains manually available for compatibility.
The conductor alone integrates results and shared progress; no nested conductor or CLI worker is used.
A multi-agent pattern for your business solution describes the **generated runtime**, distinct from the build roster.
There are exactly three normal approval gates: Azure deployment scope, functional scenario suitability and GitHub
publication. Complete imported input needs no routine brief, architecture or challenge approval.
Genuine missing requirements, actual permissions and central-policy conflicts still stop affected work.

### What happens after you import a scenario?

1. The portal saves your brief and prepares a scenario-specific handoff.
1. It opens the repository in VS Code and requests the real `az-01-conductor` custom-agent chat.
1. Copilot reads the handoff and existing scenario evidence, then works in that VS Code context.
1. At stage boundaries, Copilot writes short JSON progress reports.
1. The browser polls for those reports, normally every four seconds, and refreshes the dashboard.
1. When a decision is needed, review the relevant milestone and respond in the portal or existing VS Code chat.
1. After actual working-reference suitability approval, the conductor automatically delegates composition
   in this same conversation, then offers exact-scope GitHub publication now/later.

While waiting for the first agent report, the scenario status card offers **Check VS Code permissions**.
Manual permissions may pause an action, but the portal cannot detect pending prompts; use the button to inspect
the existing chat. **Allow all** is optional and can permit destructive actions without ordinary confirmation.
For a consistent run, consider using one high-performing model throughout; available models change over time.

Before starting, sign in to Azure CLI, azd and GitHub. The **Connections** panel checks each local CLI
independently and warns when the last checked Azure CLI and azd accounts or tenants differ. The azd tenant is
an unverified claim from its default management token in the portal's context; a scenario can target another tenant.
The portal does not store or send tokens to the browser. Each **Connect** button opens a separate VS Code
agent chat to guide sign-in; complete it there, then check again. Matching accounts and tenants do not prove
deployment permissions. These observations do not prove an individual agent session has access or authorize
deployment or publication.
The last result remains in the current browser tab across refreshes until the tab closes; recheck after switching accounts.

Select **Diagnose** for Azure, azd or GitHub to check its CLI availability, named HTTPS endpoints and
authentication separately. Azure probes cover public-cloud sign-in and management, not sovereign clouds or
scenario-specific endpoints. GitHub probes cover the website and API. The Python HTTPS probes use configured
proxy settings without sending proxy credentials; a proxy that requires authentication can reject them.
A response may come from an intermediary, and tools can use different proxies or certificates. Authentication
failures can also involve network or configuration problems; use **Check** for details. Diagnostics do not prove
deployment permissions. Results are saved in the current tab and can become stale; sign-in clears affected results.

The progress board shows each stage's latest reported status, current-stage update and next stages where reported.
Expand **Stage details** for its purpose and reported update or next action. The completed scenario
brief includes a formatted project overview. Architecture lists the proposed services and components;
the separate diagrams stage shows the completed visuals.
**Build & validate** shows the scenario stages and deployment and suitability decisions.
**Create hack** shows challenge, starter, coach and package-validation progress.
After a current package validation, select the scenario under **Skillable Deploy** to preview it and review
publication. The separate publication decision still requires your explicit approval.
Each approval review appears inside its related deployment, scenario-validation or publication stage.
Deployment reviews show the resource group, subscription, region, resources, estimated cost, access changes
and important considerations instead of technical file lists. Confirm the review and select **Approve: Deploy Azure**;
the portal finds the existing scenario chat when sending your response. No manual chat-linking step is required.
If delivery fails or cannot be confirmed, follow the displayed error; do not assume deployment has started.
The button first shows **Approval sent**, then **Deployment approved** once the agent records your decision.
If deployment fails, the portal shows **Deployment needs repair**. The agent diagnoses the failure and coordinates
repairs and validation. When ready, a new review explains what went wrong and what was fixed;
confirm it and select **Approve: Retry Azure deployment**. A previous approval never submits that fresh review.
These are reports, not a live activity indicator or proof of success. Full limitations remain in decision reviews.

The active browser workflow does **not** launch background Copilot CLI workers, schedule implementation stages,
call a model itself or supervise an agent process.
Its **Agent conversation** pane can relay an explicit message to the already linked native conversation.
Brief confirmation and change requests use dedicated fingerprint-bound controls in that same conversation.
The System page runs shared diagnostics on request. The portal also supports explicitly confirmed local
scenario deletion; neither action implements scenarios or deploys Azure resources.

> [!IMPORTANT]
> A browser status is the latest **reported state**, not a live process monitor.
> Switching tabs, refreshing the board or reopening a chat does not grant permission or restart the build.

### Delete a local scenario

Stop any active scenario or composition work first. In **Build & validate**, select the scenario and choose
**Delete scenario**. Alternatively, type `delete the selected scenario` in the portal's Agent conversation.
In the confirmation dialog, type the exact scenario name and confirm that work has stopped.
In the native `az-01-conductor` chat, request deletion and type the exact scenario name when asked.

Deletion permanently removes the local scenario folder, packages, approval evidence and portal history,
including its catalog entry. It does not delete Azure resources or editor chat history; Azure resources may
continue to incur charges. The standard adjacent `azd-projects` junction is supported. A link to another
location is refused rather than deleted. Export or back up anything you need first.
If an unlinked same-name folder exists, deletion stops without changing either folder. Inspect it before proceeding.
If a later import finds an unlinked adjacent folder with no scenario or history, use **Review unlinked workspace**
to inspect the path and explicitly confirm deletion, or preserve the folder and choose another input name.
The portal does not assume the folder belongs to the deleted scenario.

### Recover a scenario

For a scenario in **Needs attention**, select it in **Build & validate** and choose **Recover scenario**
next to **Delete scenario**. For reported running work, **Check / resume in existing chat** is available even
without a stop signal. After two minutes without a progress report or linked chat signal, the board marks
activity as unverified under **Needs attention**; linked scenarios without timestamps are also unverified.
This does not mean work has stopped: a long-running operation may be silent. The last reported stage and
last chat signal are separate; neither proves current activity.
An older portal runtime may not expose chat signals; restart it when active work has safely stopped.
Check the existing chat and background work before requesting a resume.
Choose **Check status in VS Code** to reopen the same chat without sending a message. The native session
indicator can show its current state, but it does not verify background processes. The portal shows a blocker,
the reported next action and independent-work details when the agent supplies them; older reports may not.
Type the exact scenario name in the confirmation dialog, or in a new chat response when requested.
The agent inspects the blocker and existing evidence, then resumes verified work within existing permissions.
This does not reset milestones or grant deployment approval.
If delivery is uncertain, check the existing chat rather than sending another request.

If a reuse source changed, review and reselect its current version or choose **Build fresh instead**;
the agent must reassess the brief and you must confirm it again. If the original source is unavailable,
restore it or choose another starting point. Existing work is not overwritten.
Source review rejects suspected embedded credentials; generated password variables are not credentials.

## Clone the repository and choose your starting route

You need a GitHub account with working GitHub Copilot access in VS Code, and, for deployment,
an Azure subscription with suitable permissions and model capacity.
Copilot access and Azure access are separate; being signed in to one does not sign you in to the other.
Use a local Windows workspace for the documented launcher, native editor bridge and File Explorer experience.
The automated native installer targets Windows x64; it is not an ARM64 installer.
Do not assume WSL, Remote SSH, a browser-only editor or a container has the same local bridge/session support.

If Git or VS Code is missing, install them through your approved software channel or the official downloads
in the [manual inventory](#manual-tool-inventory-and-official-downloads).
Then clone into a writable development location, not a protected system directory:

```powershell
git clone https://github.com/petender/HackBuilder.git
Set-Location .\HackBuilder
code .
```

An organization-provided source archive is also usable after extracting the complete repository.
Keep the hidden configuration folders: the agents and skills are not just the visible root documents.
All commands below assume the repository root is your current directory.
Use your own clone path; the illustrated machine's paths are not required.

For a first run:

1. Review the repository, open it in VS Code and make your own Workspace Trust decision.
1. Follow the setup routes below; use **Check** before deciding what needs installation.
1. Sign in to Copilot and Azure explicitly. Docker is optional maintenance tooling, not a normal scenario gate.
1. Install the local bridge for the full portal experience: reopening chats, confirming briefs and sending messages.
1. Launch the portal and run both **System** diagnostics.
1. Create a business brief, optionally refine it, and follow the existing agent conversation.
1. Review cloud scope before deployment, then inspect the working reference before approving suitability.
1. Let the conductor compose after suitability approval and export only the appropriate audience's validated package.

You can instead start directly in VS Code by selecting **az-01-conductor** and asking:

> Build me a hack for a retail business: a Foundry agent that answers product questions using approved
> documents and checks store inventory through a tool. Prepare the design and costs before deployment.

The optional `/run-conductor` manual skill enters the same workflow, not another orchestrator.
After pulling customization changes, reload customizations or open a fresh chat so the editor can discover them.
For existing work, resume its known chat rather than starting duplicate execution.

## Prepare your machine and open FBC Builder

### Prepare once

Use the [setup choices below](#choose-manual-or-online-setup), not just the System diagnostic.
We provide an opt-in online PowerShell installer under
[`system-tools`](system-tools/README.md), as well as manual download links.
The [prerequisite guide](PREREQUISITES.md) covers authentication and detailed troubleshooting.
Before your first scenario:

1. Open this repository as the active VS Code workspace and review Workspace Trust.
1. Sign in to GitHub Copilot and confirm custom agents are available.
1. Confirm the VS Code `code` launcher is available to the local portal.
1. Prepare Python, Git, PowerShell, Azure CLI, azd and Bicep for the minimum shared System profile.
1. Add SDKs, diagram/validation packages and local Docker only on the host selected to do that work.
1. Sign in to Azure CLI and azd using the intended account and compatible tenant/subscription context.
1. For browser-to-existing-chat navigation, brief confirmation and portal messages, install the local
   [Scenario Chat bridge](tools/vscode-chat-bridge/README.md) as documented there.
   The bridge requires VS Code 1.143 or later and a trusted local workspace.

The portal itself uses Python's standard library.
The broader toolchain is needed to generate and validate the reference, not simply to render the page.
Do not install arbitrary packages in response to a scenario delay; use the documented diagnostics first.

### Choose manual or online setup

Run these commands from the repository root in PowerShell. Windows PowerShell 5.1 can bootstrap setup;
PowerShell 7+ is still required for scenario work. Follow your organization's script approval/signing policy.
The scripts do not bypass execution policy.

| Route | Best when | What happens |
| --- | --- | --- |
| Manual | Automated installation is not permitted. | Use the official links below; run checks afterward. |
| Online installation | You want one opt-in Windows flow. | Downloads and installs missing tools using WinGet. |

**Setup requires internet access; the repository contains no offline installer bundle.**
Install Microsoft App Installer through your approved software channel if WinGet is unavailable.
Native packages come from WinGet, Python dependencies from pip, and Bicep from `az bicep install`.
Actual builds need approved feed access, and Copilot/Azure sign-in needs connectivity.
For an air-gapped machine, use your organization's separately approved complete software/package mirror;
this repository does not supply or certify one.

Check the minimum System profile first; this installs nothing:

```powershell
.\system-tools\Install-SystemTools.ps1 -Mode Check
```

Preview installation without downloading or installing anything:

```powershell
.\system-tools\Install-SystemTools.ps1 -Install -WhatIf
```

The System page's **Set up missing prerequisites on Windows** action also presents these user-run steps.
Continue independent scenario analysis while setup is pending. Before installation, finish in-flight portal
requests and active work using shared tools or the workspace, including legacy workers. Stop the verified portal:

```powershell
python scripts\start_portal.py --stop
```

If stopping fails, resolve the reported issue; do not bypass the installer's idle checks.
To download and install missing tools,
review vendor agreements and explicitly select `-Install`:

```powershell
.\system-tools\Install-SystemTools.ps1 -Install -AcceptPackageAgreements -Verbose
```

The script installs only missing/failed native tools, creates or preserves the selected Python environment,
installs only selected Python packages when needed, downloads the selected Azure CLI Bicep component,
and reruns the complete selected checks.
WinGet selects available releases; existing compatible versions are preserved rather than forcibly downgraded.
Readiness checks verify supported versions and behavior, not equality with a pinned installer baseline.
Timestamped messages distinguish already-ready tools, installation, verification, manual actions and failures.
`-Verbose` streams command details/output. JSON outcomes go to the ignored `system-tools\reports` folder.
An installer exit alone never means the toolchain passed.

Docker is optional and its licensing is a separate choice. The default profile does not install it.
After reviewing [Docker's Windows requirements and subscription terms][docker-download],
prepare working WSL 2.1.5+ and virtualization, then explicitly permit Docker installation:

```powershell
.\system-tools\Install-SystemTools.ps1 -Profile full -Install -AcceptPackageAgreements -AcceptDockerLicense -Verbose
```

The script does not enable WSL/Hyper-V, restart Windows or start Docker.
Docker Desktop is unsupported on Windows Server; its Linux engine must run only when local Docker builds are selected.
An installed but stopped/misconfigured Docker engine is reported for manual repair, not reinstalled.
Some vendor installers require administrator approval or a reboot; setup does not relaunch itself elevated.

Setup no longer prepares or uses `system-tools\cache`; offline/download-only modes and cache parameters are removed.
Existing local caches are preserved but ignored by Git, as are reports and scenario `.packages` restore folders.
Do not force-add downloaded dependencies or redistribute third-party installers through the source repository.
Downloads can be large, especially Docker and the .NET SDK; allow several GB of space.
For a host without supported WinGet packages, use the official manual sources below.

Node.js and GitHub CLI are selected by purpose, `-IncludeContributorTools`, or explicit `-Profile full`.
Use `-Profile deployment` for a deployment-only machine, or `authoring`, `validation`, `diagrams`, `m365`
and `publication` for other specific work. See the [profile matrix](PREREQUISITES.md).
Use `-Mode Check` for read-only checks or `-SkipVSCode` if VS Code is managed separately.
Setup does not install Copilot extensions or sign you in.
See the [setup reference](system-tools/README.md) for reports and exit codes.

After setup, open a fresh terminal/VS Code, complete Copilot and Azure sign-in yourself,
start Docker's Linux engine as needed, and rerun **Check**. Restart the portal with
`python scripts\start_portal.py` even if checks remain unmet, then rerun affected diagnostics in System.
Keep dependent work blocked until its actual required checks pass; independent work may continue.
The installer does not update the portal's saved diagnostic results or grant Azure deployment permission.

### Manual tool inventory and official downloads

You can install everything manually. Prefer your approved software channel or these official sources.
Select installers for your OS/CPU; automated installation depends on WinGet package availability for your host.
The default minimum profile does not require Docker, Functions Core Tools, k6, the .NET SDK or Graphviz.
The inventory below includes optional tools. Install only the profiles selected for this host's work.

| Tool | Official source | Verification / requirement |
| --- | --- | --- |
| WinGet / Microsoft App Installer | [Installation guide][winget-download] | Required for automated native installation |
| Python 3.10+ | [Python downloads][python-download] | `python --version`; bootstrap selects 3.13 if missing |
| Git | [Git for Windows][git-download] | `git --version` |
| PowerShell 7+ | [PowerShell installation][pwsh-download] | `pwsh --version`; 5.1 alone is not enough |
| .NET **10 SDK** | [.NET 10 downloads][dotnet-download] | `dotnet --list-sdks`; stable 10.x, not just runtime |
| Native Graphviz | [Graphviz downloads][graphviz-download] | `dot -V`; Python's graphviz package is not enough |
| Azure CLI | [Azure CLI installation][az-download] | `az --version` |
| Azure Developer CLI | [azd installation][azd-download] | `azd version` |
| Azure CLI Bicep component | [Bicep installation][bicep-download] | `az bicep install`, then `az bicep version` |
| Docker Desktop | [Docker Windows setup][docker-download] | `docker info`; responsive **Linux** engine |
| WSL 2 / virtualization | [WSL installation][wsl-download] | `wsl --version` and `wsl --status`; manual OS setup |
| Functions Core Tools 4+ | [Functions local development][functions-download] | `func --version` |
| Grafana k6 | [k6 installation][k6-download] | `k6 version` |
| Visual Studio Code | [VS Code downloads][vscode-download] | `code --version`; 1.143+ for the local bridge |
| GitHub Copilot | [Copilot setup in VS Code][copilot-download] | Install/enable, sign in and review Workspace Trust |
| Scenario Chat bridge | [Local bridge instructions][bridge-setup] | Required for full portal chat/brief controls |
| Node.js LTS, npm/npx | [Node.js downloads][node-download] | Included in setup; `node --version` must be 22+ |
| GitHub CLI | [GitHub CLI downloads][gh-download] | Included in setup; `gh --version` |

The Python environment is also required, not just a global Python installation.
Ordinary clones use repository `.venv`. Windows OneDrive/SharePoint clones use
`%LOCALAPPDATA%\FBCBuilder\.venv`, with a notice explaining why dependencies must stay outside sync.
Select the same destination as setup and the launcher:

```powershell
$environmentPath = python -B scripts\check_prerequisites.py --environment-path
if ($LASTEXITCODE -ne 0) { throw 'Could not select the Python environment.' }
if (-not (Test-Path -LiteralPath $environmentPath)) { python -m venv $environmentPath }
& "$environmentPath\Scripts\python.exe" -m pip install --requirement requirements.txt
& "$environmentPath\Scripts\python.exe" -m pip check
& "$environmentPath\Scripts\python.exe" -B scripts\check_prerequisites.py --system
```

Do not recreate or overwrite an existing environment; preserve and repair it if necessary.
For synced clones, the launcher and setup scripts use the external folder so package updates keep `cacert.pem` there.
Do not upload the environment or ZIP it to work around SharePoint certificate rules.
See [OneDrive and SharePoint guidance](PREREQUISITES.md#onedrive-and-sharepoint) for moving an older environment.
[`requirements.txt`](requirements.txt) is authoritative. Current minimums and official package pages:

- [diagrams on PyPI](https://pypi.org/project/diagrams/): `>=0.23.4`.
- [matplotlib on PyPI](https://pypi.org/project/matplotlib/): `>=3.8`.
- [Pillow on PyPI](https://pypi.org/project/pillow/): `>=10.0`.
- [Checkov on PyPI](https://pypi.org/project/checkov/): `>=3.0`.

The checker verifies package minimums, dependency consistency and a real PNG render, not merely imports.
Generated .NET apps restore their own packages using the repository's approved
[`NuGet.Config`](NuGet.Config) feed. Corporate proxy/certificate issues need an approved IT fix,
not disabled TLS verification.
The portal needs no Node/npm installation task, Copilot CLI or Python Playwright/Chromium baseline.
Scenario-specific browser tests or other extra tools must be documented separately when chosen.

[winget-download]: https://learn.microsoft.com/windows/package-manager/winget/
[python-download]: https://www.python.org/downloads/windows/
[git-download]: https://git-scm.com/downloads/win
[pwsh-download]: https://learn.microsoft.com/powershell/scripting/install/installing-powershell-on-windows
[dotnet-download]: https://dotnet.microsoft.com/download/dotnet/10.0
[graphviz-download]: https://graphviz.org/download/
[az-download]: https://learn.microsoft.com/cli/azure/install-azure-cli-windows
[azd-download]: https://learn.microsoft.com/azure/developer/azure-developer-cli/install-azd
[bicep-download]: https://learn.microsoft.com/azure/azure-resource-manager/bicep/install
[docker-download]: https://docs.docker.com/desktop/setup/install/windows-install/
[wsl-download]: https://learn.microsoft.com/windows/wsl/install
[functions-download]: https://learn.microsoft.com/azure/azure-functions/functions-run-local
[k6-download]: https://grafana.com/docs/k6/latest/set-up/install-k6/
[vscode-download]: https://code.visualstudio.com/download
[copilot-download]: https://code.visualstudio.com/docs/copilot/setup
[node-download]: https://nodejs.org/en/download
[gh-download]: https://cli.github.com/
[bridge-setup]: tools/vscode-chat-bridge/README.md

### Sign in and verify the intended Azure context

Sign in to GitHub Copilot using the VS Code account controls and verify that **az-01-conductor**
and **HackCreator Agent** appear in the agent selector.
If they do not, check the active workspace, enabled Copilot features, trust and organization policy.
The installer does not install/sign in to Copilot for you.

For Azure, inspect existing authentication before changing anything:

```powershell
az account show --output table
azd auth login --check-status --no-prompt
```

If either CLI is not signed in, complete its interactive login yourself:

```powershell
az login
azd auth login
```

After login, run the two verification commands again.
Confirm the intended account, subscription and tenant in the actual output and in the agent's target review.
If a different subscription is selected, deliberately resolve that outside the portal using your approved CLI process;
do not assume the agent should change shared defaults.
Never paste passwords, access tokens or authentication caches into chat.
GitHub CLI authentication is needed only if you choose GitHub publication.

Azure sign-in does not prove deployment rights, role-assignment rights, service-provider availability,
model quota, regional capacity or permission for Entra directory changes.
The agent must verify the exact design within your authorized scope.
Requirements, scoping and local design can proceed before those cloud permissions are granted.

### Install the local Scenario Chat bridge

The complete browser experience needs the local VS Code extension, not a hosted service.
Use bridge **0.4.3** from this repository with VS Code **1.143+**.
Messaging was introduced in 0.3.0, but this checkout uses the new extension identity and routes from 0.4.0;
an older installed publisher is not a compatible replacement.
Neither portal startup nor the system-tools installer installs this extension.
A passing System check does not prove that the bridge is installed or running.
The repository includes the ready-to-install VSIX. In the repository's local VS Code window,
run **Extensions: Install from VSIX**
and select `tools\vscode-chat-bridge\scenario-chat-0.4.3.vsix`.
Use the same VS Code profile that owns the existing scenario chat.
Run **Developer: Restart Extension Host**, or **Developer: Reload Window** if activation still has not occurred.
Keep the intended repository open and trusted.
Review any extension-URI permission prompt yourself.
Maintainers rebuilding the bridge after source changes can use the packaging steps in the [bridge reference][bridge-setup].

In that window's Extensions view, search `@id:fbcbuilder.scenario-chat` and confirm version **0.4.3**
is installed and enabled. Then use **Open scenario chat** on an existing scenario and check that its
original conversation opens with retained history. This tests navigation without submitting a message.

Initial `code chat` handoff can work without the bridge, but **Confirm brief**, **Save changes**,
**Open existing agent chat**, **Send message** and the three workflow approval buttons depend on it.
If delivery is uncertain, inspect the original native chat before trying again.
A missing acknowledgement can also mean a disabled extension, wrong profile/window or blocked URI prompt;
it does not by itself prove a missing installation.
See the [bridge reference][bridge-setup] for verification commands, error troubleshooting and association repair.

### Open the browser app

From the repository root in PowerShell:

```powershell
.\Start-FBCBuilder.cmd
```

Alternatively:

```powershell
python scripts\start_portal.py
```

The launcher starts a local server or reuses a healthy, compatible server for this workspace,
then opens the Create scenario homepage at its loopback address when no portal tab responds.
If an existing tab responds, it shows a refresh request instead. Choose whether to refresh:
reloading discards unsaved drafts. Your browser may not bring that tab to the foreground.
Saved publication reviews remain available in Skillable Deploy.
Restored completed reviews are collapsed and show their recorded source; older reviews may not have source details.
Use the address the launcher opens; do not expose the portal on a public interface.
The normal server uses port 8765.

On Windows, a separate **FBC Builder - Browser App Runtime** console hosts the server.
Keep it open while using the browser; minimize it if desired.
Closing that console stops the portal, not deployed Azure resources.
Closing a browser tab does not stop the runtime console or Copilot.
To stop or restart the local portal from the repository root, use:

```powershell
.\Stop-FBCBuilder.cmd
.\Restart-FBCBuilder.cmd
```

Restart stops the verified portal, starts it again and requests a refresh in an existing tab or opens a new one.
Finish any in-flight portal action first; scenario chats and Azure resources are not stopped or changed.
The launchers verify the recorded listener, process, workspace and user before stopping it.
If ownership cannot be established, they report the problem and leave the process running.
After a backend update, restart the portal and reload the page.

You can also select **az-01-conductor** directly in VS Code and ask it to build a scenario.
Its interactive startup hook opens the portal; hosts without that hook use the helper once.
Opening the portal alone does not submit a brief or start a scenario.

### Check the System page

Although **System** is navigation item 4, it is useful before your first build.

1. Open **System**.
1. Expand **Check tools and existing Azure sign-in**.
1. Read and select the consent checkbox for read-only diagnostics.
1. Select **Check prerequisites**.
1. Inspect failures, affected stages and suggested remedies.
1. Select **Check Azure sign-in** to verify the existing Azure CLI and azd identities.
1. Resolve gaps outside the diagnostic and recheck after the relevant environment changes.

The shared profile covers minimum builder/deployment tools, not local Docker or every authoring dependency.
It does not change when you select a different scenario or different services.
**Ready** requires both that minimum toolchain check and the Azure sign-in check to pass.
Earlier profile-version reports are not proof that the current profile passed.

Checks do not install tools, start Docker, sign you in, change Azure defaults,
query resource readiness, grant RBAC or deploy anything.
A green System result is not proof of model quota, regional availability or a working scenario.
The scenario agent checks those separately within the scope you authorize.

> [!NOTE]
> The walkthrough screenshots show **System: Not checked**.
> That describes the saved diagnostic state at capture time, not a recommended setup step to skip.
> Requirements and design can proceed without cloud access; later stages still need their actual dependencies.

## Navigate the browser app

| Navigation area | Use it for | Important behavior |
| --- | --- | --- |
| **1. Create scenario** | Import requirements/data or adapt a local reference. | Opens the scenario chat in VS Code. |
| **2. Build & validate** | Follow milestones, read reviews and preview files. | Incomplete references stay here. |
| **3. Create hack** | Compose, validate and export packages. | Only eligible references appear here. |
| **4. System** | Check shared tools and existing Azure sign-in. | No scenario selection is required. |

Use **Working scenario** or a scenario card to select a project in Build & validate or Create hack.
The lists are phase-specific: eligible approved references move to Create hack rather than appearing in both boards.
An empty selector can therefore mean the scenario belongs to the other phase.
Navigation preserves your current form and selection in the page; it does not submit your form.
Browser Back/Forward also navigates the sections.

Use **Appearance** at the top right to choose **System**, **Light** or **Dark**.
System follows your operating-system appearance.
Explicit preferences persist in that browser when local storage is available.
On narrower screens, the left navigation becomes a compact menu.

## Step 1: import your scenario

The banner at the top of the portal shows the **hack type**, **project** and **current stage** of the selected
scenario.

On **Create scenario**, choose the **Type of hack** or leave it on the input pack's declared platform (FBC when
none). FBC and M365 Copilot build today; the other types are listed but not available yet. M365 Copilot challenges
use Copilot Chat and Microsoft 365 apps; tick **Use agents** or **Use Copilot Cowork** only when you want them (a
pack declaring `m365-agents` or `m365-cowork`, or a brief that asks, also counts). The lab tenant setup is assumed
to be in place. A minimal pack is
enough: a brief and your data files. Enter a scenario name and review its identifier, then choose an input folder
or ZIP.
Include at least one Markdown file and any supporting data; their names and folders are unrestricted.
The requirements specialist reviews the files and asks about material missing or conflicting information.
Business units are optional: omit `businessUnits`, use `null` or `[]`, or provide descriptive labels.
Supplied units shape the scenario, but no unit selection is required.
The limit is 1,000 files; large inputs require sufficient browser and server memory. Import trusted files only,
because expanding a large ZIP can exhaust memory or disk space. The portal copies the pack into
`generated-scenarios\<slug>\input`, then opens the scenario agent in VS Code.

To adapt an existing reference, select it and review its brief before importing.
The source remains unchanged; the requirements specialist checks source/target fingerprints before allowed copying.
Legacy scoping-only reuse retains its explicit revised-brief confirmation.
The agent uses supplied synthetic data and keeps held-back and protected files restricted.
Importing is not deployment or suitability approval; architecture is technical work, not a routine decision gate.
The agent reads cost and region constraints from the imported input and does not ask you to select or
reconfirm them during scoping or architecture. The allowed-resource policy fixes the permitted region
and configurations; conflicts or unavailable capacity are reported as blockers.
The deployment review still includes targets and expected costs.

### Who supplies the data pack?

FBC Builder always supplies a "supplied data pack." You may import existing data, but a synthetic pack
referenced in your brief is not something you must create or upload yourself.
The builder preserves your imported records and authors missing scenario-specific JSON/CSV data, mappings,
history, held-back cases, protected scoring keys and loaders. Generated files are labelled as generated;
they are not presented as original uploads or evidence that Azure tests passed.
Genuine unresolved business choices still need your answer, while independent data authoring continues.

## Reuse an existing scenario without inheriting its deployment

You can build fresh, accept a suggested starting point, or explicitly inspect a known local source.
Reuse is a design/code starting point, not permission to use another deployment, credentials or approvals.
All adaptations use a separate new project slug and require fresh target validation and suitability approval.

### Choose a source during upload

1. Select the input folder or ZIP containing the new target requirements and data.
1. Enter a scenario name and check the derived identifier. A valid input name is pre-filled.
1. Choose an available **Existing scenario to adapt** and select **Review selected source**.
1. Inspect the source brief, then select **Import and open scenario chat**.

The chosen scenario identifier and uploaded requirements define the target. Source copying retains
fingerprint/source-safety checks.
Complete imported input adds no routine brief approval; legacy scoping-only reuse retains confirmation.
Source selection is fingerprint-bound and does not inherit credentials, deployment state or approvals.

### Choose or change a source during brief review

If available, use **Compare catalog starting points** on the saved brief.
A late source choice, or choosing to build fresh instead, is a scoping-only revision:
the agent assesses it, binds a new reviewed brief and waits for fresh confirmation.
Confirmation pauses until that assessment is recorded.
The original saved request remains unchanged.
If dispatch fails, use the saved change-request controls rather than recreating the project.

After required source checks (and legacy scoping confirmation where applicable), the requirements task prepares
an allowlisted copy in an empty, isolated workspace
and reconciles keep/change/remove decisions. Fitting implementation is preserved rather than blindly regenerated.
Target business rules, synthetic data, personas and affected tests must be updated.
The source remains read-only.
Environment settings, parameter-value files, build outputs, deployment/runtime evidence, packages,
secrets, consent records and approvals are not inherited.
If source fingerprints change before selection/preparation, reload and inspect the source again.
Copy/reconciliation reports are local preparation evidence, never runtime acceptance.

## Step 2: continue in VS Code

VS Code opens the scenario conversation with the saved handoff attached.
Available shared prerequisite and identity observations can also be attached.

![VS Code Copilot chat with the scenario handoff and shared System reports attached][screen-04]

*Figure 4. The browser hands context to the actual editor conversation.*

The unique chat trace shown in the handoff is an association identifier, not an Azure credential.
You do not need to copy it or paste a chat link into the browser.

In VS Code:

1. Verify the repository workspace and intended scenario.
1. Let Copilot read the saved brief and any existing reference evidence.
1. Answer real business or architecture questions there.
1. Review requested tool permissions according to your organization's policy.
1. Keep this conversation as the place to request changes and authorize scenario work.

The portal shows **Check VS Code permissions** above the selected scenario or hack.
It opens the reminder for a scenario with no reported milestones or detected milestone artifacts;
otherwise it starts collapsed. You can open or close it yourself.
Use **Open chat to review permissions** if work appears idle: **Manual permissions** can pause tool or
terminal actions until you approve them in VS Code. Manual mode does not mean that every action needs approval.
The reminder is guidance, not detection: the portal cannot see the selected permission level or native prompts.

**Open scenario chat** in the browser locates and reopens the existing scenario conversation.
It does not send a new prompt, restart the agent or grant additional permissions.
If the bridge reports an error, use the existing chat manually and resolve the bridge setup;
do not repeatedly create replacement conversations.

## Step 3: follow Build & validate

### Follow all scenarios in Overview

After submission, the browser moves to **Build & validate**.
Use **Working scenario** for the selected phase, or open **Overview** in the navigation
for the all-scenario kanban board.
Overview contains each scenario once, grouped by its reported status: pending, in progress, approval/input needed,
completion or unavailable state. It follows the current reference, hack or publication phase rather than
showing future tasks as active work. Empty status columns are omitted.
Each card shows the scenario title, current workspace/stage, latest report and its timestamp when available.
Both running states share **In progress**. Cards needing repair or revalidation have an amber glow, a light tinted
fill and an **Updates needed** badge. If no work is reported running, those cards appear under **Pending** instead;
there is no separate **Needs attention** column. Approval and input requests keep their own columns and receive
highlighted badges. The badges are textual as well as colored, and highlights adapt to light and dark appearance.
Select a card to open the relevant workspace; this does not start work or grant approval.
Build & validate and Create hack no longer repeat the scenario boards.
Create hack's selector excludes references that have not reached hack creation; existing reported hack work remains
inspectable without authorizing new composition.
Use **Refresh** for an immediate update; normal polling also refreshes the view.

![Build & validate board showing the selected feedback-campaign scenario in Starting][screen-05]

*Figure 5. Earlier board layout; the board now lives in Overview. Starting means no first agent report has arrived yet.*

| Board label | Meaning | Your next action |
| --- | --- | --- |
| **Ready to start** | A saved brief is available. | Open its scenario chat when ready. |
| **Starting** | A handoff was sent; activity is not yet established by a report. | Check the VS Code handoff. |
| **In progress** | Work is reported running; highlighted cards need updates. | Open a highlighted card for the issue. |
| **Pending** | Work has not started, or a highlighted repair is awaiting continuation. | Open the card for details. |
| **Your approval needed** | A current deployment, suitability or publication review awaits you. | Review its scope. |
| **Your input needed** | The agent has a specific question. | Respond in the scenario conversation. |
| **Completed** | The current hack or publication phase is complete. | Continue to the next available phase. |
| **Building** | A legacy scenario reports work in progress. | Read the latest summary; let its chat continue. |
| **Waiting for you** | A genuine decision is needed. | Read the request and respond in chat. |
| **Scenario approved** | Current suitability approval is recorded. | Continue in Create hack when eligible. |
| **Ready to export** | Packages have current validation; no build is active. | Download audience-specific ZIPs. |
| **Status unavailable** | Existing files have no current progress report. | Inspect the existing scenario and chat. |

A completed individual step does not make the entire scenario complete.
Older projects can have files without modern reports; the portal does not turn those files into passed tests.
For multi-agent scenarios, current task reports take precedence over historical stage blockers while work is running.
An older or missing chat update does not move reported work to **Needs attention**; activity remains unverified.
Actual reported failures, blockers, stop requests and pending user decisions remain visible.
Multi-agent scenarios have one overview: current focus, status, latest update and next step.
The board groups **In progress - updates needed** with **In progress** and adds the **Updates needed** badge.
In stage details, the longer status still means work continues while earlier results or reviews need revalidation;
it does not mean deployment succeeded or that you should approve again.
Detailed **Needs attention** reports remain visible, but their board cards use **Pending** with the same update badge.
The overview lists those items and identifies the next action. Fresh approval controls appear in their related stage.
Stage cards show one reported milestone and its timestamp; earlier reports are collapsed under **Stage details**.
The stage report remains visible alongside a recent concise public chat update, when available. Otherwise the latest
observed action appears, with older actions collapsed under **Recent activity**. The read-only feed includes only
short, single-line conductor commentary that passes its sensitive-content filter, or known action names from the
exactly linked session. A later chat message may be excluded by the filter, so the shown update need not be the latest.
It excludes private specialist messages, reasoning, commands and tool output.
It requires portal backend version 48 or later. These updates are not proof of success and never grant authority.
When an agent reports completion but the current workflow receipt is still pending, the stage shows both the
reported outcome and the need for verification rather than presenting it as verified completion.
Azure deployment then reads **Deployed (reported)** instead of **Pending**, with the newer completion-report time,
an amber verification marker and any approval-verification error. Other stages use **Completion reported**.
The agent must reconcile the receipt; this does not request another deployment or certify live tests as passed.
An old stop signal alone does not mark a multi-agent scenario failed; genuine reported blockers remain visible.
The legacy status panel and task queue are hidden for multi-agent scenarios so they cannot compete with the overview.
**View current stage** jumps to the relevant stage and its review. Stale review scope is collapsed as historical
information, never presented as a fresh authorization request.
**Open scenario conversation** opens the existing chat. Scenario action buttons, including local deletion,
are visible in the overview without a **More actions** collection.
If agent-owned work is blocked or pending without a current approval/input request or a reported running task,
**Continue work** appears directly in the overview. **Agent action needed** is not a request for your approval.
Read the next step, select **Continue work**, and confirm the scenario name. This sends a guarded continuation
to the existing conversation, asking the conductor to inspect current activity, repair and revalidate unfinished work,
or identify the exact external action needed. It does not reset stages, grant new authority or bypass approvals.
Delivery remains visible beside the button; uncertain delivery cannot be sent again automatically.
Polling never sends a continuation. A new stage report unlocks another request; check VS Code if none arrives.
Stage headings show when completion was recorded, including **Updated work completed** after reported rework.
A newer restart report removes an old green completion label and marks its previously completed dependents
**Needs update** until the agent reconciles them. Progress reports cannot establish new completion or cloud consent.

### Read the nine reference milestones

Scroll below the board to **Scenario milestones**.
Completed rows remain visible as later work progresses.
Each row can show a status, summary and report timestamp.

![Initial scenario milestone checklist with zero of nine milestones completed][screen-06]

*Figure 6. Empty boxes mean no completion report is recorded, not proof that no work exists.*

| Milestone | What it establishes |
| --- | --- |
| **Scenario description** | Business story, users, rules, scope and acceptance criteria are recorded. |
| **Architecture** | Services, identity/data paths, deployment choices, costs and trade-offs are documented. |
| **Architecture and runtime diagrams** | The resource design and business execution flow are rendered. |
| **Bicep infrastructure** | Infrastructure and azd wiring are implemented and locally checked. |
| **Application development** | The real reference application, synthetic fixtures and integration are implemented. |
| **Creation review** | Conductor schema/architecture/policy-and-wiring review; key stays `local-validation`. |
| **Azure deployment** | The authorized reference scope has been deployed. |
| **Live runtime validation** | Real model, agent and app behavior is verified, including required error cases. |
| **Scenario suitability approval** | You explicitly approved this working reference for use as the hack. |

These are evidence milestones, not a stopwatch or a rigid process scheduler.
Copilot can repair or revisit earlier work without opening a new implementation agent.

### Read confirmed and revised brief states

**Your scenario brief** is expanded when review is needed and collapses after confirmation is sent.
Select its heading to reopen it. A changed brief opens for a fresh review.

For the currently confirmed scoping brief, **Scenario description** can display **Brief confirmed**
instead of the superseded input wait.
After a change request, it can show **Changes saved - revision pending**.
These are display states, not completion of requirements, architecture or deployment.
A changed brief needs fresh confirmation, and running/failed/completed work is not hidden.
The original reports remain under **Agent-reported steps**.

### Understand tool permissions

The next screenshot returns to VS Code while Copilot works.
The highlighted permission area belongs to the editor, not the browser.

![VS Code chat during implementation with the editor tool-permission area highlighted][screen-07]

*Figure 7. Permission controls and model labels depend on your VS Code/Copilot installation.*

**Allow all** can allow potentially destructive tool calls without further confirmation.
It is optional, not a requirement for FBC Builder.
Use narrowly scoped approvals where appropriate and follow your organization's policy.
The portal cannot choose this setting for you or copy a session-only grant to another chat.
For fewer interruptions, consider **Assisted permissions** where available, or save narrowly scoped approvals
for the current session. Review proposed actions and targets; neither option guarantees that every action is safe.
The installed `code chat` launcher has no permission-level flag. New Copilot session defaults can be configured
by the user or administrator through `chat.defaultConfiguration`'s `approvals` property; the portal does not change it.
See [VS Code approvals and permissions](https://code.visualstudio.com/docs/agents/run/approvals).
The model shown in the screenshot is not a required or pinned model.

> [!WARNING]
> Tool permission is not Azure deployment consent, Entra directory consent,
> working-scenario suitability approval or authorization to deploy an event.

### Understand milestone indicators

![Scenario description and architecture completed while reference implementation continues][screen-08]

*Figure 8. Two completed milestones do not imply deployment or live acceptance has passed.*

| Milestone status | Meaning |
| --- | --- |
| **Completed**, green check | That milestone has completion evidence or its required current approval/receipt. |
| **Running**, spinner | Work was reported as underway. It is not a live process heartbeat. |
| **Not started / unreported**, empty box | No completion report is recorded. |
| **Artifacts available** | Relevant files exist, but completion/testing has not been established. |
| **Awaiting approval**, question mark | Read the summary to identify the actual decision and prerequisites. |
| **Blocked**, exclamation mark | A prerequisite, authorization or external constraint prevents that stage. |
| **Failed**, exclamation mark | An attempted operation or check failed. |
| **Handed off** | A handoff is recorded; it does not establish that the agent is running. |

Timestamps are displayed in your browser's local date/time format.
Read the summary as well as the icon: **Awaiting approval** is not an invitation to skip unresolved runtime checks.
An outstanding failed, blocked or waiting stage takes priority over an unrelated later completion report.
Expand **Agent-reported steps** when you need the underlying per-stage summaries.

## Use Agent conversation in the portal

**Build & validate** and **Create hack** have an additive **Agent conversation** pane.
On screens at least 1,200 pixels wide it sits in a sticky right-hand column;
on smaller screens it stacks below the selected scenario content.
It supplements the boards, milestones and latest-status displays rather than replacing them.

The pane shows:

- Messages you explicitly sent through the portal.
- Concise agent-written reports, including intermediate updates from the same stage.
- Stage, timestamp and delivery status, with the most recent 100 entries shown.

It does not mirror the complete native conversation, private reasoning or raw tool transcripts.
Work that the agent did not report is not inferred.
The milestone list still keeps the latest report for every stage even when older conversation entries roll off.

To use it:

1. Select the scenario in the correct phase.
1. Confirm the pane identifies the expected project and **Scenario** or **Hack composition**.
1. Enter a question, answer or correction without secrets; messages accept up to 8,000 characters.
1. Press Enter or select **Send message** once. Use Shift+Enter for a new line.
1. Read the dispatch status and wait for an agent report or inspect the existing native chat.
1. Use **Open existing agent chat** for full context and native permissions.

Messages go to that phase's **existing** linked conversation.
The pane cannot create a replacement chat or start composition before approval.
Scenario and composition histories and unsent drafts are separate.
Drafts survive navigation within the open page but not a reload; saved messages/reports survive portal restarts.
Conversation state stays local and is excluded from learner exports.
Reports refresh through the normal four-second poll; polling never sends or retries a message.

**Sent to editor** means dispatch was acknowledged, not that Copilot ran or completed the request.
An **uncertain/unconfirmed** result may already have reached the editor:
check the native conversation before sending again.
Only a proven pre-dispatch failure is safely eligible for explicit retry.
Do not delete delivery records to force a resend.
If the bridge is out of date, upgrade it, restart its extension host, restart the portal and reload the page.

Use the dedicated milestone controls for brief, reviewed deployment and suitability responses.
They relay your decision to the existing VS Code conversation; native tool permission prompts remain there.
A message receipt itself records none of those approvals and does not authorize an event rollout or publication.

## Step 4: review and authorize Azure work

Local preparation can produce code, diagrams, tests, a target proposal and a cost estimate before deployment.
The agent must not treat selected services or editor tool permissions as cloud consent.
Readiness reads, what-if and writes must each stay within your actual authorization.

When requested, review the deployment milestone or use **Open scenario chat** to see:

- The exact account, tenant, subscription, region, resource groups and environment targets.
- The architecture and security/access paths, including how private resources will be managed and tested.
- Required Azure resource operations and any separate Entra directory operations.
- Authorized readiness/what-if results and checks still pending.
- Expected cost, assumptions, ongoing charges and limitations.
- What was already authorized and what additional scope, if any, needs your decision.

The deployment milestone shows the review and the next action before secondary chat and change controls:

1. If the decision is unclear, select **Ask agent to prepare readiness checks**. This asks the agent to clarify
   the request and reuse prior consent; it does not authorize Azure checks or deployment.
1. If read-only authorization is needed, review the exact targets and select
   **Authorize reviewed read-only checks and continue**. This does not authorize deployment.
1. Once the agent reports all required pre-deployment checks passed and local work completed, review the results
   and scope. If deployment authorization is still needed, select **Authorize reviewed Azure deployment and continue**.

The agent reports actual results and limitations; the portal does not independently verify them.
Failed, unknown or deferred checks are not passes. The shared System results do not prove this scenario's
target, access, policy, quota or what-if readiness. Existing matching consent is not routinely requested again.
If an older report needs reconciliation, **Ask agent to update readiness results** requests an update without
granting Azure permissions. The deployment report appears after an agent-reported completed or failed attempt.
Each authorization action sends your decision to the existing scenario conversation and requests continuation.
You do not also need to select **Continue within existing approvals** or **Open VS Code chat**.
Continue within existing approvals grants no new deployment authority; details, changes and stop remain available
under **Other actions**.
Native VS Code tool-permission prompts, if any, remain separate.
If the reviewed scope changes, review the current plan again; a display-only progress update does not invalidate it.
Separate directory permissions and scenario suitability are not included.
If the review panel is unavailable, ask the scenario agent to save a `deployment-review.md` with the proposed
scope and refresh the portal. You can also review and respond directly in the existing chat.
If the portal asks for a restart, first finish or stop active work safely; then restart it and reload the page.

![Local checks completed with Azure deployment and live runtime validation blocked pending authorization][screen-09]

*Figure 9. This captured stop is correct: local success does not permit cloud deployment or suitability approval.*

In this screenshot, implementation and local tests are complete, but deployment and live validation have not run.
The stated cost ceiling and authority requirements belong to that example only.
First resolve the deployment review; do not approve suitability just because local tests passed.

You can authorize the exact reviewed operations, request a design change or stop.
For example:

> Proceed with the exact Azure targets and operations in the reviewed deployment plan,
> within its stated budget and security constraints. Do not deploy coach/team environments or publish anything.

Use that wording only after checking the actual plan and resolving any directory-operation questions.
It is not blanket consent for future resources or unrelated environments.
Matching prior same-scenario approval can be reused; material new scope requires a focused review.
The builder resolves a planned resource-group name from saved targets, local azd settings or its naming convention.
You do not need to invent one. Its exact proposal belongs in the review before authorization.
A group that does not yet exist is a deployment dependency, not a missing business answer;
read-only permission does not allow its creation merely to run what-if.
Depending on the azd version and template, `azd provision --preview` may offer to create that group first.
The agent must obtain any missing scoped write authorization before allowing it.
Real host, tenant, policy or RBAC denials remain blockers, not something permissive tool settings can bypass.

After authorization, the conductor delegates deployment and live validation and repairs only affected components.
Bicep/application may run in parallel after architecture completes with disjoint files;
shared azure.yaml wiring is integrated serially. Reported completion is not proof of actual runtime behavior.
Both diagrams remain final deliverables before live-validation and suitability review, not implementation gates.
Apply the [reusable support and creation contract](
.github/skills/hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract):
reuse Storage JSON/CSV, the authenticated viewer, workspace monitoring and managed-identity/RBAC support.
The coach/reference adds Foundry configuration; learners get common support and a Foundry account and build
their projects/agents. Key Vault is only for genuine secrets; non-secrets use outputs/app settings.
Creation review is one conductor-owned pass, not local mocked/unit/integration/client/UI scenario tests.
There is no mandatory local SDK/Docker/Checkov gate. The authorized cloud path builds the app once, or reuses
a reviewed unchanged image; actual app/data/agent behavior is verified after deployment for every destination.
When a repaired deployment explicitly reuses a successful image, the current review binds its original approved
build receipt, run, source, definition and immutable digest. Original timestamps and approval remain unchanged.
The source-build helper refuses another build under a reuse-only review; this avoids an accidental billable retry.
The current review decision and actual image/artifact checks still apply before dependent setup continues.
A failed returned task alone does not revoke unchanged fingerprint-bound consent. After repair review, reuse
same-scope approval; changed scope/security/cost/targets/infra/review artifacts or explicit retry review needs
exact current consent. Actual restrictions, denials and stale guards remain binding.
The approved central policy permits Application Insights' provider-created default Failure Anomalies rule
and its default action group. Their expected creation is not a pre-provisioning blocker.
The agent must verify the actual footprint after deployment; custom alerts or notification channels remain excluded.
A provisioned resource or a responding homepage is not enough.
The expected proof includes model inference, agent invocation, application chat,
required grounding/tools and a negative case.
It also includes the deploying user's administrative and data-plane access to every scenario component,
not just the application's managed-identity access.
Private workloads need a usable operator browser/CLI path as well as automation access.
Sample application passwords are local app accounts, not Azure credentials;
deployment-specific participant and coach access records belong in private files, not public guides.
Use the live app URL and demonstration guide supplied by the agent to inspect the business outcome yourself.

## Step 5: approve the working scenario

Deployment approval and suitability approval answer different questions:

- **Deployment:** may the reviewed cloud operations run against these targets?
- **Suitability:** does this proven business scenario work well enough to become this hack?

Before approving suitability, review the story, diagrams, live application, runtime results,
demonstration, costs and known limitations.
If something is wrong, ask for changes in the existing conductor chat.

For a current validated review, the portal shows **Working scenario suitability**.
After reviewing the scenario and results, check the confirmation box and select **Approve scenario for hack**.
The portal sends your decision to the existing scenario agent, which verifies the reviewed snapshot and records it.
Sending is not recorded approval. After verifying and recording your actual suitability approval,
the conductor automatically starts composition; the portal does not execute tasks or deploy an event.

When satisfied, give an explicit response such as:

> I approve this working reference scenario as suitable for the hack.

The agent records your actual decision against a fingerprinted review snapshot using the workflow helper.
You do not need to edit approval JSON manually.
If the reference or relevant evidence changes, the helper can require revalidation and renewed approval.
An older approval or an existing package is not permission to bypass review of a changed reference.

Once all nine reference milestones are complete and current suitability approval is valid,
the scenario moves from **Build & validate** into **Create hack**.
For older scenarios, a current validated-package receipt plus current approval can establish eligibility
without rewriting missing historical reports; explicit incomplete or failed reference stages still prevent the move.

The conductor waits at suitability review. After your actual approval is recorded against the reviewed reference,
it automatically delegates serial composition in the same conversation.
Event deployment still needs a separate explicit request; GitHub publication needs its exact-scope decision.

## Step 6: create and export the hack

### Automatic composition and optional manual compatibility

1. Approve the proven scenario's suitability in the existing conductor conversation.
1. The conductor records actual approval and delegates challenge, starter, coach and validation tasks serially.
1. Follow progress in **Create hack** and let composition validate the learner and private coach packages.
1. Review GitHub publication now/later after validation; no routine challenge/starter approval is needed.

For standalone compatibility, **Create hack materials** can open a manual **HackCreator Agent** context
only after current approval and when no conductor build/composition is active.
Do not run that manual context concurrently with the conductor against the same scenario.

**Overview** groups all scenarios by their current status, including **Ready for hack creation**, **Building hack** and
**Completed hack creation** for legacy hack workflows. Native multi-agent workflows show their current task status.
Select a card to open its milestones and actions, or use **Working scenario** in Create hack.
**Refresh** in Overview updates the board without starting work.
Completion requires the current package validation and export gate; a reported build is not proof of agent liveness.

Composition uses the approved reference, not a newly invented solution.
Normal composition remains in the existing orchestrator conversation; **Open scenario chat** returns to that owner.
A manually opened HackCreator keeps its separate compatibility handoff trace.

![Hack creation showing separate challenge, starter, coach and validation milestone progress][screen-10]

*Figure 10. Hack authoring has its own four-milestone checklist; in-progress packages are not export-ready.*

| Hack milestone | Result |
| --- | --- |
| **Hack challenges** | Progressive learner challenges and supporting content derived from the approved outcome. |
| **Participant starter** | The minimum deployable/access foundation, not the completed reference solution. |
| **Private coach materials** | Sanitized full reference, coach guidance, answers and private Finale notes. |
| **Hack package validation** | Local builds/tests, content and isolation checks with a current receipt. |

The standard experience has three core challenges and a fourth page with two optional bonuses,
totaling 150 allocated build minutes,
within a three-hour event including kickoff and wrap-up.
Learners build toward business outcomes rather than receiving the complete architecture and answers at the start.
Every new scenario must list and confirm what is provided to learners and coaches in the existing design review.
The [provisioning inventory](
.github/skills/hack-builder-workflow/SKILL.md#learner-and-coach-provisioning-inventory) covers resources, apps,
test data, access, setup and what learners must build.
The minimum starter supplies required support apps and test-data tooling unless building them is an explicit task
with usable instructions. If learners need an app to test data and no build task is specified, the builder supplies it.
This does not complete their assigned agent exercises or authorize deployment.

Industry intake and Skillable authoring support are separate catalogs.
Check the current [supported authoring industries][industry-catalog] before planning a package.
An unsupported industry requires an explicit support extension or a revised and reapproved scenario;
it must not be silently mapped to another industry.

### Export the right audience's files

When current validation passes and no build is in progress, the portal offers:

- **Export learner ZIP:** learner content and the participant starter.
- **Export private coach ZIP:** the full coach solution and private coach guide.
- **Open package folder:** opens the existing local packages directory in Windows File Explorer.

An existing package folder can be browsed before validation finishes.
Opening it neither validates the contents nor unlocks exports.
The screenshot shows this distinction: one of four milestones is complete and folder browsing is available,
but validation is still running.

> [!CAUTION]
> The local package folder contains private coach materials as well as learner materials.
> Distribute only the learner ZIP to participants.
> Never send the entire scenario folder or private coach ZIP as learner instructions.

Keep deployment-specific passwords and access records private.
Public templates and distributed materials must not contain live credentials.
For larger exports, the portal's 200 MiB limit can require using the agent-generated release archives in VS Code.

### Final Skillable repository

Every future hack composition prepares a public GitHub-ready repository at:

```text
generated-scenarios\<project>\packages\Skillable Repository\
```

It contains **Challenger Assets**, **Coach Assets**, **Challenger Instructions** and
**Coach Instructions**. Each asset folder has its own deployment and initialization scripts.
Both require the subscription ID and resource group, with no default target.
The first three challenge pages complete the core; the fourth contains two optional bonus steps.
The coach guide lists what each team should complete before moving on.

The GitHub repository is public, including coach solutions and guidance, even if Skillable shows
only the matching instructions to each audience. Never put secrets or private evidence in it.
After validation, the agent proactively asks whether to publish now or later.
If you choose to publish, it guides GitHub sign-in if needed and helps you choose a new public
repository or an existing one. A new repository is recommended.
For reuse, review the exact additions, replacements and deletions.
Confirm the account, target repository, branch and publication before the agent creates or changes anything.
Creation review and local package validation do not deploy Azure resources or publish a Skillable lab.
Existing scenarios are not repackaged automatically.
See the [delivery contract](.github/skills/skillable-lod-authoring/references/skillable-deployment-package.md).

Use **Skillable Deploy** to preview an existing Skillable repository, including one created by
someone else. Choose a local folder, existing scenario, public GitHub repository or public HTTPS
ZIP. **Test with Test Data** uses the local files under `TestAssets\Skillable Repository`.
The preview opens automatically and groups file names into expandable folders. It also displays
resources, blocking checks and limitations; it does not perform full
ARM JSON Schema validation, deploy Azure resources or verify Skillable import.

Enter the GitHub account, owner, repository and branch, then select **Publish...** to open an
agent review. The agent reviews the entire publication scope and any existing-branch changes.
The GitHub username identifies the intended account but does not sign you in. VS Code GitHub
authentication is separate from GitHub CLI; the agent checks the CLI account and guides GitHub
sign-in if needed. During device sign-in, the portal displays the code reported by the agent and a copy button.
Enter it only at the linked GitHub device-login page. The portal does not perform sign-in or store tokens.
No Azure subscription or tenant is required to publish a repository.
Coach content is public in a public repository. Confirm creation and publication in chat after
reviewing the destination and limitations. A handoff is not publication; the page displays the
agent's subsequent report. **Open chat to review and approve** reopens the verified existing conversation without
sending a message or approving publication. It requires bridge 0.4.1 and the updated portal runtime.
Resource policy and content-safety checks still apply.

### Event rollout and publication are separate

Package completion means the hack is authored and locally validated, **not** that participant environments exist.
If you want an event rollout, explicitly request it and provide the team count, from 1 to 20.
The rollout uses one coach environment and isolated numbered participant environments,
with separate resource groups and azd environments.
Team IDs are zero-padded, and participant environments never reuse the reference or coach resource group.
Completion requires real validation of every requested target.
A minimum starter without an application does not need a fabricated application URL.
Review its targets, costs and authorization separately.

Likewise, exporting a ZIP does not create a GitHub repository, push content or publish Skillable instructions.
The agent offers GitHub publication after packaging, but proceeds only with your explicit confirmation.
Azure resources can continue to incur charges after you close the browser or VS Code.
Review cleanup with the agent against the exact scenario/event scope; do not delete shared resources indiscriminately.

## Find your files and return later

### Reference files in the browser

In **Build & validate**, scroll to **Reference files**.
Select a listed document, source file or diagram to preview it.
Markdown renders as formatted content; source files display as text and supported images display inline.
The portal is a viewer, not a general-purpose file editor.
Some relative links in Markdown previews remain inert; open the source in VS Code when you need full navigation.

After the reference moves into Create hack, use VS Code for full reference browsing
and **Open package folder** for the generated package files.
The hack view deliberately emphasizes milestones, exports and folder access rather than listing every file.

### Workspace layout

The logical scenario location is `generated-scenarios\<projectSlug>` under the repository.
New workspaces normally use a junction to the adjacent physical `azd-projects` folder.
That is why the screenshot's package path begins with `C:\azd-projects` rather than the repository folder.
Existing legacy workspaces remain in place.

Typical outputs include:

- Requirements, architecture assessment, architecture/runtime diagrams and implementation documentation.
- Infrastructure under `infra`, application source under `src` and azd wiring.
- A deployment summary, runtime evidence, `scenario-validation.json` and a demonstration guide.
- Fingerprinted review/approval state in `workflow-state.json`.
- After composition: a package contract, supporting-artifact inventory and audience-specific packages.

The package layout is:

```text
packages/
  coach/          Full deployable reference for coaches
  participant/    Minimum learner starter
  hack/           Public learner instructions
  coach-guide/    Private solution guidance and Finale
```

Portal-local state is stored separately under `.fbcbuilder-portal`,
or the existing legacy `.hackbuilder-portal` state directory.
It includes saved briefs, handoffs, status reports and conversation associations.
These local state folders and generated scenarios are ignored by Git by default;
they are not automatically published or backed up by committing repository documentation.

For implementation details, see the [portal documentation](portal/README.md),
[customization inventory](AGENTSEXPLAINED.md), [workflow contract][workflow-contract]
and [FBCBuilder DEV Guide](FBCBuilder-DEV-Guide.md).

### Resume without starting over

1. Reopen the repository in the same intended VS Code workspace/profile.
1. Run the portal launcher again; it reuses a compatible healthy server.
1. Open **Build & validate** or **Create hack**, depending on the scenario's phase.
1. Select the existing scenario.
1. Use **Open scenario chat** for the saved reference conversation,
   or return to the existing HackCreator conversation for composition follow-ups.
1. Read the most recent summary and timestamp before asking the agent to continue.

Closing or reloading the browser does not reset the scenario and is not a stop command for Copilot.
Closing VS Code can interrupt agent work; the browser may still show its last running report.
Ask to resume from the saved brief and evidence rather than rebuilding from scratch.
Do not run two chats or an old legacy worker against the same scenario concurrently.

## Troubleshoot common situations

| Situation | What to check or do |
| --- | --- |
| Import fails | Choose a valid folder or ZIP containing the required requirements file. |
| The portal does not open | Run the launcher in a terminal; read the error and verify Python/setup. |
| An outdated server is reported | Inspect its reported PID and active work; safely stop only that server. |
| VS Code receives no handoff | Check `code`, agent discovery, sign-in, Workspace Trust and the portal error. |
| The project stays **Starting** | Inspect the chat and tool prompts. A handoff does not prove activity. |
| **Open scenario chat** fails | Check the bridge, editor version and URI prompt; use the existing chat manually. |
| Chat association is ambiguous | Use the bridge's repair command only for the known existing conversation. |
| Brief/message is unacknowledged | Inspect the native chat first; do not blindly resend uncertain delivery. |
| Send message is unavailable | Start/link that phase through normal controls; use the current 0.4.2 bridge. |
| Recent portal features are missing | Restart an outdated backend safely, reload the page and update the bridge. |
| Suggested source is unavailable | Metadata is not source code; restore the source separately or build fresh. |
| Reuse says the source changed | Reload the source and review it again; do not bypass the fingerprint check. |
| Brief confirmation pauses after choosing reuse | Wait for source assessment and a revised brief, then confirm anew. |
| The dashboard looks stale | Select **Refresh**, read the timestamp and inspect the chat for actual activity. |
| **Needs attention** persists | Resolve the outstanding blocked/failed stage; unrelated progress cannot clear it. |
| Files exist but boxes are empty | Ask Copilot to verify and report results; file availability is not completion. |
| Deployment is **Blocked** | Read the reason: authority, readiness, policy, quota and access need different remedies. |
| System tools pass but System is not **Ready** | Also run **Check Azure sign-in** and resolve identity mismatches. |
| Docker is installed but the check fails | Start Docker Desktop's Linux engine and wait for readiness, then recheck. |
| The scenario is absent from Build & validate | Look in Create hack; approved eligible references move phases. |
| Create hack has no scenario | Check reference milestones, approval and blockers in Build & validate. |
| Composition is unavailable | Check approval, phase eligibility, active work and existing validated packages. |
| ZIP exports are unavailable | Wait for current validation and active work to finish; folder existence is not enough. |
| Approval/validation is stale | Revalidate and renew the review/receipt; do not edit state to force readiness. |

The portal intentionally reports missing or ambiguous chat identity rather than opening an arbitrary conversation.
It does not repair authentication, reset permissions or infer consent from an older screenshot.
If the issue is a real host/tenant restriction, follow the approved resolution path rather than bypassing it.

## Share source and protect local work

Share the repository through Git or a reviewed **source-only** archive, not a ZIP of your working directory.
Keep the canonical agents, skills, templates, catalogs, research references, bridge source,
HOWTO and screenshots with the source.
Each recipient installs their own dependencies and authenticates their own identities.
The portal does not require Copilot CLI workers or a Python browser installation.

Do not distribute:

- Local portal state under `.fbcbuilder-portal` or `.hackbuilder-portal`.
- Generated scenario junctions or the adjacent physical scenario folders without a separate sanitized review.
- `.azure`, `.private`, authentication caches, passwords, keys, environment files or deployment access records.
- Virtual environments, installer caches/reports, build outputs, test outputs or personal editor/session state.

These are generally ignored by Git; ignored does not mean safe to include in a file-system archive.
Never force-add ignored files to make a source share look complete.
Do not delete a colleague's local evidence or deployed resources when preparing handoff.
Git does not back up ignored scenario work or the adjacent `azd-projects` folder:
use your approved secure backup process for those, including any needed local chat associations.
Public catalog metadata can survive source sharing while its actual source reference remains unavailable.

## Branding, compatibility and further references

The product-facing name is **FBC Builder**.
Use [Start-FBCBuilder.cmd](Start-FBCBuilder.cmd) and this HOWTO as the main entry points.
The former overview README has been consolidated here rather than maintained as a second user manual.
Duplicate legacy guide and launcher filenames have been removed, not retained as compatibility copies.

Stable compatibility names intentionally remain unchanged:
`az-01-conductor`, `HackCreator Agent`, canonical skill directory IDs, executable script APIs,
and existing scenario environment variables.
Current portal state is under `.fbcbuilder-portal`, moved in place with saved native conversation links intact.
When upgrading another checkout, stop its portal and rename its previous product-state directory to this name;
do not merge separate histories or alter the saved JSON records.
The theme key is `fbcbuilder-theme`; select Light or Dark again if desired after migration.
Bridge **0.4.0** uses extension/URI identity `fbcbuilder.scenario-chat`.
Install the updated bridge and restart the extension host before reopening chats through the portal.
New handoffs use FBC-branded trace labels; discovery still recognizes earlier labels.
Existing deployments, identity ownership markers, original scenario files, consent and approval evidence
are not rewritten for branding. Historical references inside that evidence are not current portal paths.
The historical screenshots above are not captures of the latest controls.

For deeper or task-specific detail:

- [FBCBuilder DEV Guide](FBCBuilder-DEV-Guide.md): implementation, ownership, contracts and developer validation.
- [Prerequisites](PREREQUISITES.md): tool checks, environment/PATH, NuGet and identity troubleshooting.
- [System tools](system-tools/README.md): online installation, reports and repository hygiene.
- [Portal reference](portal/README.md): detailed local browser behavior.
- [Scenario Chat bridge](tools/vscode-chat-bridge/README.md): packaging, session discovery and editor integration.
- [Customization inventory](AGENTSEXPLAINED.md): discoverable agents/skills and dated execution findings.
- [Repository conventions](AGENTS.md): contribution boundaries and actual validation commands.
- [Workflow contract][workflow-contract]: canonical scope, evidence, approval and resumption rules.

## First-run checklist

- [ ] I opened and trusted the correct repository workspace.
- [ ] I prepared the documented toolchain and checked existing Azure CLI/azd sign-in.
- [ ] I understand that browser reports are not live agent supervision.
- [ ] I entered a business-focused brief with a valid unique slug and industry.
- [ ] I checked the pattern, any supplied business units and optional architecture priorities.
- [ ] I continued in the real VS Code scenario chat.
- [ ] I reviewed exact targets, operations, costs and security before authorizing cloud work.
- [ ] I saw real runtime evidence and inspected the working application.
- [ ] I explicitly approved suitability separately from deployment.
- [ ] I let the conductor compose after actual suitability approval and waited for package validation.
- [ ] I kept learner and private coach exports separate.
- [ ] I treated event rollout, publication and cleanup as explicit scoped operations.

[screen-01]: docs/images/fbc-builder/01-create-scenario.png
[screen-02]: docs/images/fbc-builder/02-workflow-pattern.png
[screen-03]: docs/images/fbc-builder/03-design-priorities.png
[screen-04]: docs/images/fbc-builder/04-vscode-handoff.png
[screen-05]: docs/images/fbc-builder/05-scenario-board.png
[screen-06]: docs/images/fbc-builder/06-initial-milestones.png
[screen-07]: docs/images/fbc-builder/07-vscode-permissions.png
[screen-08]: docs/images/fbc-builder/08-reference-progress.png
[screen-09]: docs/images/fbc-builder/09-deployment-review-boundary.png
[screen-10]: docs/images/fbc-builder/10-hack-progress.png
[industry-catalog]: .github/skills/skillable-lod-authoring/references/industry-catalog.md
[workflow-contract]: .github/skills/hack-builder-workflow/SKILL.md
[reuse-guide]: #reuse-an-existing-scenario-without-inheriting-its-deployment
