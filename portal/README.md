# FBC Builder visualization portal

The portal is a small local management/view layer. **The real VS Code Copilot agents do the work.**
There is no background Copilot CLI runner, stage scheduler, Azure sign-in manager,
portal approval engine, scenario prerequisite pipeline or worker retry loop in the normal entry point.
`az-01-conductor` is the single user-facing owner and delegates bounded specialists through native Copilot `task`.
Only the conductor writes workflow/progress and integrates specialist results.
Normal imported-input work has exactly three approval gates: Azure deployment scope, functional scenario
suitability and GitHub publication. No routine brief, architecture or challenge approval is added.
Genuine missing requirements, actual permissions and resource-policy conflicts still block affected work.
After actual suitability approval, the conductor automatically composes in the same orchestrator conversation.
The portal displays progress and relays explicit review-bound user decisions; it never executes tasks or cloud commands.

New scenarios start by importing a folder or ZIP containing at least one Markdown file and any
supporting files. Names and folders need not follow a fixed layout. Enter a scenario name;
the portal displays its lowercase, hyphenated project identifier before import.
An already valid folder or ZIP name pre-fills the name; other input names can be used unchanged.
Business units are optional; missing, null or empty `businessUnits` remain unspecified.
Supplied labels are preserved and do not have to match the historical catalog.
An optional reviewed source can guide adaptation, but the uploaded requirements define the target.
The requirements specialist reviews the original files together and resolves material gaps or conflicts.
The source remains read-only; deployment state, credentials and approvals are never inherited.
Imports have a 1,000-file limit but no fixed size limit; large inputs require sufficient browser and server memory.
Import trusted files only: expanding a large ZIP can exhaust available memory or disk space.
After a handoff, the selected scenario highlights that it is waiting for the agent's first report.
The handoff does not prove the agent started; use **Check status in VS Code** if no update appears.
An already-reported unfinished stage is **Work pending**, not **Starting**.
Its next action and owner remain visible, along with any independent work.
The agent-reported task queue shows completed and remaining items, local candidates and dependency blockers;
reopened prerequisites require descendant completion to be reconciled. These counts may be stale and do not
prove activity, establish authority or dispatch work. Refresh remains read-only.

For a screenshot-led walkthrough of setup, navigation, VS Code interaction, milestones and exports,
start with the [new-user how-to guide](../FBC-Builder-HOWTO.md).
For implementation, API/state contracts, native bridge integration and maintenance,
see the [FBCBuilder DEV Guide](../FBCBuilder-DEV-Guide.md).

## Portal sections

### Additive agent conversation

**Build & validate** and **Create hack** include a **Portal conversation** pane for the selected scenario and phase.
On screens at least 1000 pixels wide, it sits in a sticky right-hand column beside the scenario content.
On narrower screens, it stacks below the content; its history remains scrollable.
The Overview board and phase-specific milestones, status, timestamps, reported steps, files and exports remain available.
The pane adds a chronological view of your messages and concise agent reports, including intermediate reports from
the same stage that the latest-status display would otherwise replace. It shows the latest 100 conversation entries;
the milestone checklist still retains the latest report for every stage.
Older stage summaries remain visible without rewriting historical evidence. Unreported activity is never inferred.
Waiting milestones identify where a response is needed and can open the existing VS Code chat.
Brief and suitability reviews appear beside their corresponding milestones. The deployment review appears under
Azure deployment, even when the agent reports its pending decision under another milestone; reported statuses remain
unchanged. If the deployment milestone is unavailable, the review stays beside the reported milestone.
Readiness preparation, checks and decisions are reported under Azure deployment. Typed authorization reports
from older agents using Architecture or Local validation are recorded under deployment without changing earlier
design completion reports. The panel highlights incomplete or unreported preparation without repeating completed
milestones.
When equally urgent decisions are pending, a current deployment authorization takes precedence;
older unresolved reports remain visible.
When the diagrams milestone is reported complete, its collapsed viewer shows the listed architecture and
runtime PNGs. Missing files and preview errors are reported without changing the milestone status.
Request details and stop send directly; request changes opens an editable draft. When a deployment review is shown,
these secondary options are under **Other actions**.
**Continue within existing approvals** asks the agent to proceed only within previously granted authority.
It grants nothing new and is not shown alongside a reviewed authorization or summary-response action,
or while a readiness-authorization request needs clarification.
For a reviewed scope, use the single **Authorize reviewed read-only checks and continue** or
**Authorize reviewed Azure deployment and continue** action instead. Its panel appears before secondary
chat navigation, with the full review below the action. No separate Continue or Open chat action is required.
First authorize the specifically reviewed read-only checks if needed. The scenario agent performs them and records
their results, failures and limitations. It reports a deployment-ready decision only after all required
pre-deployment checks pass and Bicep, application and local validation are reported complete.
Review those results and the exact scope before the separate deployment action. The portal displays the agent's
report; it does not independently verify readiness. A deferred or failed check is not a pass and the agent must not
bypass its required gate. Existing matching consent remains valid and is not routinely requested again.
Earlier deployment-authorization reports did not assert that all checks passed, so they require an updated agent
report before the new action is offered. **Ask agent to update readiness results** grants no new authority.
If a group-scoped what-if needs a missing resource group, it remains pending; `azd provision --preview` may offer
to create that group first. Any missing write authorization must be obtained separately in chat.
Checks inherently requiring deployed resources remain post-deployment.
The deployment report is displayed only for an agent-reported completed or failed attempt. Before then, any
deployment-details excerpt is labeled as existing agent notes, not proof of readiness or deployment.
The legacy "Step 5" title was an artifact-template label, not a portal milestone; saved files are unchanged.
If the pending report does not identify the decision, **Ask agent to prepare readiness checks** sends a
fingerprint-bound clarification request to the existing chat. It grants no Azure query or deployment authority.
The deployment panel also shows any workspace-wide System results, which do not establish scenario-specific
target, permissions, policy, quota or what-if readiness.
An older portal server cannot offer the updated deployment-approval action: when active work has safely stopped,
restart the portal and reload the page. The portal never stops it automatically.
An approval action is available only with the relevant current review. If the agent has not saved one, request
the details or open VS Code chat; the portal cannot reconstruct the full request from a short status report.
Earlier running reports are labelled as earlier reports while a later decision is pending; they do not prove
the agent is still running or that the stage completed.
The agent reconciles earlier reports as work advances; the portal refreshes them automatically.
An earlier running report is shown as unconfirmed when newer activity exists, not as proof it is still running
or completed. Pending reviews remain visible until the response is recorded. Polling does not infer approval
or completion. A working-scenario suitability approval still requires its recorded fingerprint.
When a running or completed milestone has an earlier required milestone that is not reported complete,
the later milestone says **Needs reconciliation** and names the unresolved prerequisites. It also retains
the actual reported activity and summary; this warning does not stop work or declare an operation failed.
Independent Bicep and application work can proceed in parallel after architecture and diagrams complete,
only with disjoint file ownership. Application returns azure.yaml wiring proposals for serialized integration.
The conductor must verify the
evidence and update a genuinely resolved report; polling never changes a blocked report to completed.
An older portal server cannot check milestone consistency or offer deployment authorization with this UI.
Once active work can safely be left alone, restart the portal server and reload the page; no restart is automatic.

The existing VS Code session is still the execution backend. **Send message** or Enter relays your explicit text to that
phase's linked native conversation through the editor bridge; it never creates another session or Copilot worker.
Shift+Enter adds a new line.
**Open VS Code chat** remains available for the full conversation and native permission prompts.
Above the selected scenario or hack, **Check VS Code permissions** explains that Manual permissions may pause
tool/terminal work. **Open chat to review permissions** reopens only that phase's existing conversation,
without sending a message, creating a session or changing permissions.
The reminder does not claim to detect the current permission level or pending native prompts.
The `code chat` launcher has no permission-level flag; user/admin session defaults remain managed in VS Code,
not silently rewritten by the portal.
See [VS Code permission guidance](https://code.visualstudio.com/docs/agents/run/approvals).
Manual compatibility scenario/composition histories and unsent drafts are separate.
Normal native specialist/composition work remains owned by the same conductor conversation.
Browser drafts are not persisted across reloads;
saved messages and reported feedback survive portal restarts in local state, outside learner exports.
Reports refresh with the existing four-second status poll. Polling, navigation and history reads never send messages.

New handoffs and portal messages ask the agent to report meaningful within-stage progress, real check results,
blockers and actionable questions, not just milestone transitions. This is agent-reported feedback, not an automatic
tool transcript, private reasoning stream, process monitor or guarantee that every operation is reported.
The portal does not read conversation text from editor history to populate this pane.

Legacy scoping confirmation and reviewed deployment, suitability and publication decisions
use fingerprint-bound controls.
The decisions are relayed to the existing VS Code conversation; native tool permissions remain there.
Dispatch does not itself record approval, execute composition, deploy an event or publish.
After verifying and recording an actual suitability decision, the conductor automatically delegates composition.
The existing agent must apply its normal workflow and permission boundaries.
No new cloud authority is inferred from message dispatch.

Messaging requires [FBC Builder Scenario Chat](../tools/vscode-chat-bridge/README.md) **0.3.0 or later**.
Upgrade the bridge and restart its extension host, then restart the portal server and reload the page.
A receipt means only that the editor accepted the dispatch, not that the agent ran or completed work.
Unacknowledged or interrupted delivery remains visibly uncertain and is never automatically replayed.
Check the native conversation before sending again. Only a proven pre-dispatch failure permits an explicit retry.

Multi-agent scenarios with blocked or pending agent-owned work show **Continue work** directly in the overview,
unless a workflow approval/input request or a reported running task takes precedence.
Blocked stages say **Agent action needed**, not **Waiting**. The next step distinguishes unfinished agent work
from an approval request. Scenario action buttons remain visible, without a **More actions** collection.
The continuation uses the same exact-name confirmation, existing-conversation relay and uncertain-delivery guards
as recovery. It asks the conductor to inspect activity, repair and revalidate until phase acceptance,
or identify the exact external action needed; it never resets evidence or grants new authority.

For legacy scenarios in **Needs attention**, **Recover scenario** appears beside **Delete scenario** and sends an
explicit diagnostic and resume request to that same scenario conversation after the user types the exact
scenario name in a confirmation dialog. A recovery request in native chat likewise requires a new response
containing the exact scenario name before the agent proceeds.
The agent verifies existing evidence and continues only within existing authority; a report is not proof of
completion and recovery grants no deployment, suitability or composition approval. The button does not reset
milestones, launch a new chat or replay uncertain dispatches. Native chat requests follow the same boundaries.
For an unfinished reported stage followed by an observed chat stop request, the portal also offers
**Check / resume in existing chat** through the same exact-name confirmation and delivery safeguards.
That action is also available while work is reported as running, including when a stop signal is missing.
After two minutes without a progress report or linked chat signal, the board moves the scenario to
**Needs attention** and labels its activity unverified. A linked scenario without timestamps is also unverified.
This is a prompt to inspect the chat, not a finding that work has stopped; long operations can produce no signals.
An older portal runtime may not expose chat signals at all; restart it when active work has safely stopped.
The last reported stage and last linked-chat signal are shown separately. A stop hook runs before the turn
necessarily ends, other hooks may intervene, and hooks can be missing: current activity remains unknown.
Check the native chat and any background processes before requesting a resume; no polling dispatches work.
Old or unlinked sessions without a matching signal remain unknown and are not declared paused.
**Check status in VS Code** reopens the existing scenario chat without sending a prompt. Inspect the native
session indicator and any pending approvals there; a chat's state does not establish background process state.
The portal cannot query the native live status through its current supported bridge.

For a confirmed normal end-of-turn, the scenario stop hook asks the agent once to check for unfinished,
independently authorized work. It does not force continuation on an interrupted or ambiguous stop.
It must honor user stops, scoping restrictions, approvals and permission boundaries; it cannot
guarantee that the agent or hook runs. Blocked and failed reports can include a next action, its owner and
independent-work context. Earlier reports without these fields remain unchanged and show that the action
was not recorded.
The optional **Agent-reported work** list shows scenario-local work items, dependencies and next actions.
Its reported dependency readiness and completion evidence are claims that may be stale, not authorization or
verified success. The bounded stop check can mention up to three reported ready items to the existing agent;
it asks the agent to honor user stops, dispatches no work and does not repeat after the first continuation check.
The existing chat may also receive the candidates as advisory context on a new prompt in an active reference stage.
The portal and agent customization must be reloaded when safe to pick up changed code and instructions.
For a blocked reuse source and an empty or imported-input-only target, the user may review the current source
or choose a fresh build. The agent must reassess the source and request a new brief confirmation before copying.
Unavailable sources remain unavailable; no fingerprints or source credentials are silently inherited.
The credential guard recognizes C# variable-reference assignments but still blocks suspected embedded credentials.

The navigation keeps the cross-scenario overview separate from focused workspaces:

- **Overview**: one kanban board for every scenario, grouped by its current reported status across reference,
  hack creation and publication. Cards show the current workspace/stage, report and timestamp.
- **Create scenario**: import the requirements and data, optionally reviewing a source reference.
- **Build & validate**: selected-reference progress, deployment-review briefs, continuation and reference files.
- **Create hack**: approval-dependent composition, learner/private coach ZIP exports and local package-folder browsing.
- **Skillable Deploy**: existing package preview and reviewed publication.
- **System**: shared prerequisite diagnostics and existing Azure CLI/azd sign-in checks.

Build & validate and Create hack contain no duplicate scenario boards.
Overview includes every scenario once and omits empty columns. Its phase selection ignores unstarted future hack tasks,
keeps reopened reference work in Build & validate, and surfaces publication after a current package is available.
The board merges **In progress - updates needed** into **In progress**, using an amber glow, tinted fill and an
**Updates needed** badge on affected cards. **Needs attention** uses **Pending** with that badge instead of a separate
column, so blocked work is not presented as running. Approval/input cards keep their own columns and highlighted
badges; unreadable workflow state retains **Status unavailable** with an error highlight.
Text labels preserve the meaning without color, and the static highlights adapt to light/dark appearance.
These are display-only groupings; workflow reports, repair/continuation actions and review guards are unchanged.
When a newer completion report exists but its workflow receipt is still pending, the stage uses
**Deployed (reported)** for deployment or **Completion reported** otherwise, with the report's timestamp and an
amber verification marker. It shows the receipt's approval error when present; it does not mark the task complete,
hide live-validation failures, renew approval or rerun deployment.
The focus panel colors **Next step** text teal for informational updates and dark red, matching **Delete scenario**,
when a current review, question, continuation request or display error needs user action.
Dark appearance uses lighter teal and red text for legibility; no colored background is applied.
Active agent-owned repairs stay informational. A newer stage-matched `waiting_for_user` report remains actionable
until a later task receipt supersedes it; older reports cannot override newer task state. Classification uses
workflow state, not keywords in report text.
Selecting a card navigates to the relevant workspace without sending a message, starting work or granting approval.
Loading, errors and the empty state remain visible even when the working-scenario selector is hidden.
The working-scenario selector is shared by Build & validate and Create hack only.
It shows a loading indicator until the first scenario list arrives; routine background refreshes retain the list.
If the scenario request fails, the portal reports the error and retries automatically.
Other startup errors require a page reload.
System is workspace-wide and never requires a scenario selection.
Create hack lists references eligible for composition and scenarios with existing reported hack work.
New composition still requires all nine reference milestones completed and current fingerprint-checked suitability
approval. Missing reports, available artifacts, pending reference work and failed/blocked stages do not qualify.
Unstarted future hack tasks do not place a reference in the hack selector or reveal a pending hack workspace.
Existing hack work remains inspectable after invalidation; visibility does not grant composition authority.
Older scenarios with current approval and a current validated-package receipt also qualify when granular reference
reports are missing; explicit pending, running or failed reference stages still prevent the move.
This receipt does not rewrite missing milestone reports as completed.
Eligible scenarios remain listed while hack materials are being authored or are ready to export.
Legacy eligible references move between phase selectors. Native workflows keep reference inspection available
while hack work progresses; the Overview card always represents the current phase.
Completion requires the existing current package validation and export gate; a running report is not agent liveness.
Select an Overview card to see authoring, validation and export readiness, including completed hack validation.
Switching sections preserves the form and selected scenario; it never starts an agent or grants approval.
A selection belonging to the other phase is hidden, including its details and chat action, and restored when
returning to its phase or System. Polling updates phase membership as stage reports and approval change.
Starting a new scenario moves to Build & validate. Hash links and browser back/forward navigate the sections.
On smaller screens the left navigation becomes a compact row. Light/dark appearance applies to all sections.

### Scenario milestones

When an agent-written scoping brief exists, **Your scenario brief** appears above the milestone list.
It starts expanded while review or a retry is needed, and collapses after the current brief is confirmed
and its continuation is sent. Select the brief heading to open or close it; polling preserves your choice.
A review cue and highlighted border draw attention when a response or retry is needed.
The existing **Modify brief**, **Confirm brief**, status and error controls stay with the document.
No document box appears until a brief is available. This visual treatment does not change confirmation or approval.

Select a scenario in **Build & validate** to see its always-visible, ordered reference milestone checklist:
description, architecture, diagrams, Bicep, application, local tests, Azure deployment, runtime validation
and suitability approval. The four hack-authoring stages appear separately in **Create hack**:
challenges, participant starter, private coach materials and package validation. Each list has its own completion count.
Completed stages stay visible beside pending or blocked stages.
The deployment milestone shows `06-deployment-summary.md` after an agent-reported completed or failed attempt.
Before then, its deployment-details section may appear as clearly labeled existing notes within the review.
The notes and summary are not proof of deployment or authorization. Use the current deployment review's
authorization control instead of approving a historical summary. Its approval also
authorizes necessary read-only Azure readiness, quota and what-if checks for the reviewed targets, subject to your
explicit restrictions. It does not authorize separate Entra operations or role assignments or privilege changes
beyond the reviewed scope.
When the agent reports a genuinely missing read-only readiness decision with
`--decision readiness-authorization`, the portal shows a separate read-only action instead of deployment approval
when the review has a populated `## Read-only readiness authorization` section.
The agent must first reconcile prior user responses and reuse matching permission; the tag itself grants nothing.
Deployment approval requires the agent's explicit `deployment-ready-authorization` report and completed
Bicep, application and local-validation reports. Earlier or untyped reports offer a non-authorizing update
request instead of guessing that readiness passed.
The agent completes and reports architecture and design diagrams before changing infrastructure or application
code. If implementation is reported while a design prerequisite remains incomplete, the portal shows the
inconsistent reports and a notice; it does not hide work or schedule the agent. Diagrams are checked against
implementation later during local validation.
Running stages stand out with a purple accent rail, bold heading, filled **Running** badge and spinning icon.
Unreported stages show **Pending** on muted, dashed-outline cards; completed stages keep a green check and badge.
Waiting and blocked/failed stages retain explicit text badges, with errors highlighted in red.
These styles apply to both milestone lists, support light/dark themes and respect reduced-motion preferences.
The spinner reflects the latest running report, not independently verified agent activity.
Each card shows the recorded summary and its timestamp when available; older reports retain their original summaries.
New agent reports persist a timestamp for each stage, not just the latest overall update.
When deployment still has a running report but later live validation confirms deployment in a current
validated review snapshot, the display marks deployment complete using that evidence without rewriting
the original report. If the evidence is unavailable or stale, it shows completion as unconfirmed instead.
An older running hack-stage report no longer blocks a later current package-validation receipt when no newer
activity is reported. The individual stage remains completion-unconfirmed, and the original report is preserved.
Newer activity, an active reference stage or missing chronology continues to block export.

For a current confirmed scoping brief, **Scenario description** shows **Brief confirmed**
instead of the superseded input wait. Saved change requests show **Changes saved - revision pending**.
These display-only states use the matching brief response; they do not count as completed implementation milestones.
Changed briefs restore the agent-reported wait, and running, failed or completed work is never hidden.
The original report remains in **Agent-reported steps**.
Confirmation resumes the normal scenario workflow, starting with requirements and architecture artifacts.

### Start from an existing scenario

Choose an optional source during import and review its brief. The uploaded input defines the new target.
The saved brief's **Compare catalog starting points** control also supports a later source choice.
That choice requests a scoping-only revision and fresh confirmation before copying.

Technical profiles are portable sidecars in [scenarios/reuse-profiles](../scenarios/reuse-profiles),
outside approved reference folders. Explicit `scenario_match.py enrich` updates them, never portal browsing.
Extracted metadata stays `needs-review` until explicitly reviewed; code/design mentions are not runtime proof.
The rebuildable index is [reuse-profiles.json](../scenarios/reuse-profiles.json); manifest v1 remains compatible.
Automatic discovery requires portal backend **22**; restart the runtime and reload the page to activate it.
No bridge upgrade is needed beyond the existing brief-continuation/messaging requirements.

Source selection is bound to the manifest, brief and reusable file hashes. If any change before save or preparation,
reload the source and review again. Inferred metadata stays visibly `needs-review`;
unavailable references cannot be selected. Credential-pattern matches and nested artifact links block reuse.
Environment settings, parameter-value files, build outputs, packages, approval/consent records and runtime/deployment
evidence are not copied. The source remains untouched, and normal target design, deployment and suitability gates apply.
The baseline and reconciliation reports prove file-copy/change decisions only, never runtime success.

The checklist reads existing reports without rewriting scenario evidence. Existing source files without a report
are marked **Artifacts available**, not completed or tested. Suitability uses the current fingerprint-checked approval;
a deployment report never grants approval. Approved references move to **Scenario approved** on the board rather
than remaining at an old review prompt. Package completion still requires a current validation receipt.
Milestones appear as a vertical list: green checked boxes for completed stages, a spinner for running work,
empty boxes for **Not started / unreported**, question marks for input/approval waits and exclamation marks for failures
or blockers. Every icon has a text status; reduced-motion preferences disable spinner animation.
An empty box means no progress was reported, not proof that no work occurred.
Reported limitations remain visible in their original summaries.

## System checks before scenarios

The **System prerequisites** panel shows the minimum shared builder/deployment checklist.
The workspace-wide **Connections** panel separately checks the local Azure CLI account and subscription,
azd account and active GitHub CLI account, only when requested. It warns if the last checked Azure CLI and
azd accounts or tenants differ. The azd tenant is an unverified claim from its default management token in
the portal's context; a scenario can target a different tenant. The portal does not store or send tokens to the browser.
Matching accounts and tenants do not establish deployment permissions.
Its connection buttons open separate VS Code agent chats
to guide sign-in; the portal does not perform login. Check again afterward. The last result and check time
are saved in the current browser tab until it closes; they can become stale. The indicators do not establish
agent-session access or deployment authorization.
Each **Diagnose** button separately reports CLI availability, HTTPS responses and authentication.
Azure probes use the public-cloud sign-in and management endpoints; GitHub probes use its website and API.
These probes do not cover sovereign clouds or scenario-specific endpoints. Python uses its configured proxy
settings without proxy credentials, so an authenticated proxy may reject the probe. A response can come from an
intermediary; CLI tools may use different proxies or certificates. A failed authentication/identity check can
also have network or configuration causes. **Check** provides the existing CLI error details. Diagnostics are
remembered per tab until closure and are cleared for affected services when sign-in is opened.
Authorize read-only diagnostics, then select **Check prerequisites**.
The default `builder` profile checks Python, Git, PowerShell, Azure CLI/Bicep and azd.
SDKs, Python authoring packages, Graphviz, Docker, local Functions and load tools belong to selected work profiles,
not every deployment machine. Results include timestamps, affected stages and remedies.
System and standalone diagnostics select the same existing FBC Builder Python environment.
Selected validation checks verify Checkov execution; use that environment's PATH for the actual scan.
Changing scenario or intake selections never changes or reruns this shared profile.
Older profile-version reports display **Not checked** until the current minimum profile has been checked.
Reports persist across portal restarts; there is no timed renewal or repeated per-stage whole-machine audit.

**Check Azure sign-in** separately verifies the existing Azure CLI context and matching azd sign-in.
It saves only identity metadata, never an access token. Tenant/subscription IDs come from those tools,
not user-entry fields. Scenario handoffs reuse these observations and revalidate when necessary.
Missing sign-in or conflicting targets require an explicit resolution; no interactive login or default change is automatic.
System reports **Ready** only when the minimum toolchain and Azure CLI/azd authentication checks both pass.

Checks never install/update tools, start Docker, query Azure resources, register providers or deploy.
The portal does not automatically block requirements/design or resume scenarios based on a machine report.
Fix missing dependencies before the affected implementation stage, then recheck.
**Set up missing prerequisites on Windows** offers user-run manual or opt-in installation steps, including
safe portal stop, a no-change preview, separate agreement choices, verification and restart.
The portal never executes those steps. Continue independent work while setup is pending; finish in-flight
requests and work using shared tools or the workspace before installation. Restart even if a check remains
unmet, then rerun the affected diagnostics and keep dependent work blocked until validated.
See [the prerequisite guide](../PREREQUISITES.md).

## User flow

1. Start with `Start-FBCBuilder.cmd` or `python scripts\start_portal.py`.
1. Import a folder or ZIP containing the target requirements and sample data.
   Optionally review a source before selecting **Import and open scenario chat**.
1. Answer genuine missing requirements in the existing chat; complete imported input needs no routine brief approval.
   For an explicit legacy scoping request, review agent-written notes in Build & validate.
   **Modify brief** requests a revision; **Confirm brief** sends the reviewed brief to the existing agent.
   Neither grants Azure/Entra authority, deployment or suitability approval.
1. The conductor delegates requirements, architecture, diagrams, Bicep, app and validation through existing skills.
   Normal build requests also get a bounded gap review before architecture, without repeating answered questions
   or forcing an interview when the brief is sufficient. Scoping confirmation is not deployment/suitability approval.
1. Review and approve the exact Azure deployment scope in that VS Code chat or its explicit portal relay.
   Architecture is technical work, not another approval. Authorized deployment and live validation prove the reference.
1. Approve the working scenario's suitability in chat and record the fingerprinted approval.
   The conductor automatically delegates serial `HackCreator Agent` tasks to derive and validate the hack.
1. Review the full sanitized GitHub destination/replacement scope and decide publish now/later.
   The conductor records the current package-bound decision before any GitHub writes.
1. Browse scenario/learner/private coach files and download separate learner/coach ZIP exports.

On Windows, a newly started portal opens a console titled **FBC Builder - Browser App Runtime**.
Keep that window open while using the browser app; closing it stops the portal. You can minimize it.
The console shows a static runtime notice; diagnostic output continues to go to the portal's `server.log`.
Opening the launcher again reuses the existing healthy runtime rather than opening another runtime console.
It asks an existing portal tab to refresh, with confirmation because reloading discards unsaved drafts.
The browser may leave that tab in the background. If no tab responds, the launcher opens a new one.
Use `Stop-FBCBuilder.cmd` or `Restart-FBCBuilder.cmd` to stop or restart the verified portal for this workspace.
They do not stop scenario chats or change Azure resources. Finish in-flight portal requests first.
If the recorded process, listener or user cannot be verified, the command reports the issue without stopping it.

In Build & validate, **Delete scenario** permanently removes one confirmed local workspace and its portal
history. The portal conversation also recognizes `delete the selected scenario` and opens the same dialog.
The user must stop active scenario work, acknowledge that and type the exact slug. Standard adjacent
`azd-projects` junctions are supported; unrecognized redirects are rejected. Azure resources and editor
chat history are not deleted, so any deployed resources may continue incurring charges.
On Windows, confirmed scenario deletion can clear read-only attributes on regular entries before removing them.
Other permission failures are reported; read-only recovery does not follow redirected entries.

The first handoff opens the scenario chat. The shared working-scenario selector has one **Open scenario chat** action,
available across Build & validate, Create hack and System, including while work is running or approved.
The portal associates the conversation automatically; users do not copy chat links.
It matches the exact original handoff and workspace to read-only native editor identity metadata.
For older duplicate handoffs, the latest successful scenario progress report identifies the continuation.
Pre-portal chats require an exact original requirements attachment and matching successful progress reports.
New launches carry a unique trace ID in their request and phase-started JSON receipt.
The resulting SDK/editor session IDs, native URI and evidence are saved in the scenario's `chat-sessions.json`.
The local [Scenario Chat extension](../tools/vscode-chat-bridge/README.md) reopens that conversation without a prompt.
There are no separate link, replacement or deployment-review chat buttons.
Creating hack materials remains a distinct, approval-checked composition action, not a replacement scenario chat.
Titles are never used for matching. Only identity fields are read from editor databases; history inspection is
limited to the original request and successful progress-report evidence for matching handoffs in this workspace.
Missing or ambiguous evidence produces an explicit error, never an arbitrary association or a new conversation.

Once a phase has been launched, an unlinked follow-up resolves its recorded trace instead of creating a duplicate.
A missing extension or failed reopen never silently starts a replacement chat.
The editor's **FBC Builder: Link Existing Chat to Scenario** command remains an optional advanced repair action.
The bridge acknowledges reopening; it never submits a prompt or approves anything.
On Windows, activation uses the registered editor protocol directly, not a CLI URI relay.
Permissions, authentication, tool execution and decisions remain in the real editor session.
The portal does not proxy responses or run agents itself.

Create hack does not list every generated package file. It keeps separate validated learner and private coach ZIP
exports, plus **Open package folder** and the actual local folder path.
Folder browsing opens Windows File Explorer only after an explicit click and only for the selected scenario's
existing `packages` directory. Browsing does not validate packages or unlock exports.
The folder contains private coach materials; only the learner ZIP belongs with participants.

Outstanding failed/blocked/waiting stages take priority over a later, unrelated completion report.
For example, completed diagrams cannot hide blocked runtime validation or display “No action is needed”.
Resolve the reported issue in the existing chat, then report that stage as running/completed after actual work.

## Workflow pattern choice

The agent chooses the simplest useful runtime pattern from the uploaded requirements and the
[selection guide](../.github/skills/az-scenario-requirements/references/agentic-patterns.md).
An explicitly requested pattern is considered against the business outcome and documented with acceptance evidence.
Pattern selection does not authorize deployment or hack authoring.

## Appearance

Use the header's **Appearance** selector for **System**, **Light** or **Dark**.
System follows the operating system, including changes while the page is open.
Explicit choices use the `fbcbuilder-theme` browser preference across reloads and tabs.
After the FBC migration, choose Light or Dark again if desired; the first visit follows the system theme.
Selecting System removes the override. If browser storage is blocked, the choice still applies to the
current tab and the portal displays a notice.

## Tool permissions

The portal cannot press **Allow all** or transfer a previous chat's session-only permission grant.
The installed `code chat` launcher has no permission-level argument. Handoffs keep the existing workspace
and profile; they do not change security settings or bypass organization policy.

To reduce prompts for future chats, configure the editor's **Chat: Permissions: Default**
(`chat.permissions.default`) to **Allow all**, if supported and permitted by your installation.
Use workspace scope if that setting supports it and you want the choice limited to this repository.
Alternatively, use the tool approval dialog's workspace-level approvals for specific trusted tools.
A one-session **Allow all** selection is not a persistent default for newly opened chats.

**Allow all** permits potentially destructive tool calls without confirmation. Set it yourself only for a
trusted workspace. Do not enable global auto-approval merely for portal handoffs.
Tool permission does not grant Azure deployment consent, scenario suitability approval or event rollout authority;
business decisions still require a response in the agent chat.
See [Manage approvals and permissions](https://code.visualstudio.com/docs/agents/run/approvals).

Local preparation does not need a separate cloud-authorization prompt: the agent prepares repairs,
private execution-path proposals, implementation wiring and costs within the existing local scope.
Unauthorized Azure/Entra checks remain pending; preparation never implies permission to run them.
For a missing private execution host, the agent should recommend and price a solution before requesting a decision,
not first ask whether it may design one.

Actual same-scenario approvals survive portal migrations and expired worker receipts.
A later read-only grant does not itself revoke earlier deployment consent.
Only an actual user restriction can narrow that consent; agent-written summaries and status cannot do so.
The next review identifies existing approval and requests only missing authority or material additions,
with exact targets, Azure/Entra operations, security impact and incremental/total cost.
Required checks, host/tenant restrictions, suitability approval and separate event/publication requests remain intact.
See [authorization continuity and consolidated review][consent-review].

[consent-review]: ../.github/skills/hack-builder-workflow/SKILL.md#authorization-continuity-and-consolidated-review

## Handoff

The installed VS Code command supports custom agent modes:

```powershell
code chat --help
code chat --mode az-01-conductor --add-file <saved-handoff.txt> --reuse-window <short-instruction>
```

The backend first opens this repository in the reused window, then requests the custom agent chat.
The handoff includes the absolute workspace and exact scenario path; the agent must verify the workspace.
The optional manual composition handoff uses `--mode "HackCreator Agent"` and checks recorded suitability approval.
Normal composition is delegated by the existing conductor after actual approval, not launched by the portal.
No extension or new runtime dependency is required. VS Code/Copilot must be installed, signed in and trusted
as for a direct manual chat. Missing `code`, a CLI error or timeout is displayed explicitly.
The saved handoff text remains available if manual opening is needed.

The portal records **brief sent**, not **agent started**. Reports describe progress, not live chat activity.
It never launches `copilot`, passes permissive tool flags, changes Azure defaults or invokes deployment tools.

## Deployment review and continuation

When the agent reports `waiting_for_user` at an architecture, local-validation, deployment or review boundary,
the selected scenario shows its latest `deployment-review.md` as formatted headings, tables, lists and code.
Supported locations are the scenario root and `local-evidence/<record>/deployment-review.md`.
The most recently modified safe review is shown with its source path; arbitrary evidence files are not exposed.
Other listed Markdown files also have formatted previews. Raw HTML is displayed as text, never executed;
relative/unsafe links remain inert. No remote scripts, styles or Markdown packages are loaded.

At the Azure deployment scope decision, review the exact targets, operations,
costs and limitations, check the review confirmation and select **Authorize reviewed Azure deployment and continue**.
The portal sends your explicit decision directly to the existing scenario conversation.
It also authorizes the necessary read-only Azure readiness, quota and what-if checks for those reviewed targets,
subject to explicit restrictions. It does not approve separate Entra operations, role assignments or privilege
changes beyond the reviewed scope, event deployment or scenario suitability.
The portal checks the displayed review fingerprint and pending decision before dispatch.
The fingerprint is SHA-256 of the review file's raw bytes; display-only reports do not change it.
If the reviewed scope changes, review the current plan again. The agent must also confirm it remains current.
The fingerprint is a change guard, not an authorization receipt. Open the scenario chat for other decisions.

For the same scenario, handoffs include actual authorization and answered-decision history from **both**
`.hackbuilder-portal/projects/<slug>.json` and `.fbcbuilder-portal/projects/<slug>.json`, with source provenance.
Neither migration nor a legacy runner lease, timer or initial intake default revokes a later explicit user grant.
The agent reconciles chronology, exact targets, operation scope and actual restrictions, then continues matching
authorized work without routine reapproval. Later explicit restrictions, genuinely changed scope and actual
host/tenant denials still apply. History is not a new grant and is never copied to another scenario.
The portal neither records approval nor resumes a background runner.

For a current working-scenario review, **Approve scenario for hack** appears after validation.
Review the reference and results and check the confirmation box first. The button sends your explicit,
snapshot-bound decision to the existing scenario agent; the agent checks and records it.
Dispatch alone is not recorded approval. Once the conductor verifies and records actual suitability approval,
it starts composition automatically; the portal button never executes tasks or deploys an event.
Changed or missing snapshots block the action; uncertain delivery is reported without an automatic retry.

## Status

Only the conductor writes small JSON reports at stage changes; specialists return results to it:

```powershell
python scripts\portal_status.py finance-example --stage bicep --status running --summary "Creating infrastructure"
```

The helper atomically updates `.fbcbuilder-portal\scenarios\<slug>\status.json`
(existing installations using `.hackbuilder-portal` retain that directory).
The same folder contains the saved request and handoff text.
The status contains `stage`, `status`, `summary`, `updatedAtUtc` and a `steps` map.
It is display-only: no revisions, writer lease, timed receipt, authorization scope or agent scheduling.
The UI polls every four seconds and shows the last report time. It is not a live process monitor.
The agent updates resolved earlier reports without replacing the current deployment status, for example:

```powershell
python scripts\portal_status.py finance-example --stage bicep --status completed `
  --summary "Bicep build and policy checks passed" --preserve-current
```

The current report may include verified completions, for example
`--completed-stage "bicep=Bicep build and policy checks passed"`. The agent performs this reporting
without asking the user.

Only the agent verifying actual evidence and user responses should reconcile reports, sequentially with its
other status writes. The helper warns about unresolved earlier reports when deployment is reported; the
warning is not proof of completion or approval.

For a linked scenario chat, or one identified by its original trace-bound handoff, agent-scoped hooks remind
the agent to reconcile a blocked, failed or waiting report when work continues or the user replies. They request
a report before the turn ends if it has not changed. Handoff discovery reads session-start metadata and the
original handoff message, not later conversation or tool output; it does not create an editor chat link.
The hooks do not infer that a blocker was resolved or grant approval.
Hooks require a trusted workspace and an editor that runs agent-scoped hooks; disabled or unsupported
hooks cannot guarantee the reminder. Customization changes may require a new or reloaded agent session.

The board uses these user-facing states:

- **Ready to start**: the brief is saved but has not been handed off. Select **Start scenario chat**.
- **Starting**: the brief was sent; the agent has not reported progress yet.
- **Building**: work has been reported, including when an individual step finishes. No new chat is needed.
- **Waiting for you**: respond to the agent's request in the existing chat.
- **Needs attention**: inspect the reported blocker or failure in the existing chat.
- **Ready to export**: a current reference/package-bound validation receipt establishes package completion.
- **Status unavailable**: existing scenario files have no current progress report; check the existing chat.

An individual completed step never resets the scenario to an unstarted brief. Progress reports do not prove
that a process is still running. Stale validation receipts are surfaced, not silently accepted.

**Continue building** is a recovery/start action for unstarted, unknown or blocked scenarios,
not an active-build control.
The optional manual **Create hack materials** compatibility handoff requires current fingerprinted approval
and no build in progress. Do not launch it while the conductor's automatic composition is active.
These legacy handoffs open new chats; normal composition needs no second chat.
A waiting-for-user report directs the user to the existing chat.

The conductor's `agent_workflow.py` state records the fixed DAG and review-bound decisions;
the portal reads it and relays explicit actions but never schedules stages.
Structural/local tests do not prove native specialist invocation, Azure acceptance or publication.
Reload customizations and manually verify those execution paths before claiming live behavior.

## Files and exports

Reference documents and diagrams are listed separately from learner and private coach materials.
Learner export contains only `packages/hack` and `packages/participant`.
Private coach export contains only `packages/coach` and `packages/coach-guide`.
Files outside those boundaries, hidden runtime/authentication folders, symbolic-link escapes and common secret
file types are excluded. ZIP actions and the export API require a current package-validation receipt and
no reported build in progress. Draft files remain browsable, but do not unlock exports.
Empty learner/coach file groups are hidden.
Agents remain responsible for sanitizing packages and validating boundaries before distribution.
Exports are capped at 200 MiB; previews at 5 MiB. Existing scenario roots may be repository-managed junctions.
Markdown previews use a shared DOM-only renderer; other document previews remain inert text.

## Existing scenarios and migration

Existing scenario folders, package receipts, approval records and old portal history are preserved.
They appear without inheriting old worker failure/decision cards as current VS Code execution state.
Do not edit a scenario still owned by a legacy worker; finish or stop it before switching.
The launcher refuses to reuse the old runner server. Stop it only while idle, then relaunch.
No Azure resource or permission is changed by this migration.

`portal_visualizer.py` and `visualizer.html/js/css` are the active implementation.
The retired CLI-runner server, workflow engine, dashboard assets and runner-only tests have been removed.
Use `start_portal.py` or `Start-FBCBuilder.cmd`; there is no alternate runner entry point.
Private historical state remains local and is still read for authorization continuity, without executing old jobs.

## Validation

```powershell
python -m unittest discover -s scripts\tests -p "test_*.py"
node --check portal\visualizer.js
node --check portal\markdown.js
node --test scripts\tests\portal_visualizer.test.cjs
```

The server binds only to loopback and validates Host, Origin and Fetch Metadata.
It has no arbitrary shell, process termination, Azure mutation or agent-execution API.
