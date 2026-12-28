# FBC Builder Scenario Chat

Local editor bridge for reopening existing conversations and continuing explicit portal brief responses.
It never approves tools, changes editor security settings or creates replacement conversations.

## FBC branding upgrade

Version **0.4.0** uses `fbcbuilder.scenario-chat`, the `fbcbuilder.linkChat` command and FBC-branded URI routes.
Portal state has moved to `.fbcbuilder-portal`; native session IDs and saved conversation links are unchanged.
Install the updated VSIX, then run **Developer: Restart Extension Host** to activate the new identity and state path.
The former publisher's extension cannot handle the new routes.

Version **0.4.1** additionally reopens a uniquely verified publication chat from Skillable Deploy.
The button only opens the existing chat; it does not send a message or approve publication.
Restart the portal after updating its backend, and install the new bridge in the same editor profile.

Version **0.4.2** clarifies that a portal message's actual user text is a response in the existing chat.
Dispatch itself grants no authority; the agent must reconcile that response and earlier scoped decisions.

Version **0.4.3** supports the canonical focused-agent workflow in one conductor conversation.
The portal displays tasks and three normal reviews: deploy Azure, scenario functional and suitable,
and push GitHub. Explicit approval messages carry the exact current fingerprint and full reviewed scope.
The bridge validates that context and tells the conductor to verify it and the actual user response again.
It never records approval, dispatches tasks on a poll, runs cloud operations or creates a replacement chat.
Complete imported intake needs no extra brief, architecture or composition-start gate; after actual suitability
approval the conductor delegates composition automatically. Legacy scoping and manual composition remain compatible.

## Portal messaging

Version **0.3.0** adds `/message` to relay explicit portal conversation input to the existing scenario or composition
session. Install the updated bridge and run **Developer: Restart Extension Host** before using portal messaging.
The portal checks the running version before submitting. Existing brief continuation remains compatible.

Message text stays in a bounded scenario/phase-local JSON file, not in the extension URI.
Ordinary text is limited to 8,000 characters; full workflow review messages to 48,000 characters,
with a 256 KiB local record cap. Oversized scope is rejected, never truncated.
The bridge checks the file, request ID, phase, slug, delivery state and exact saved native session link before dispatch.
It uses the same native opener, editor-tab guard, submit API and per-request ledger as brief continuation.
Phase-scoped ledgers prevent replay without confusing scenario replies with composition replies.
An exception after attempting submit records uncertain delivery, not a safely retryable failure.
No timer, status poll or reconnect submits another message.

The fixed wrapper preserves the current agent, model, tools, phase and authorization boundaries, and asks for concise
non-sensitive `portal_status.py` reports, including meaningful within-stage progress and questions.
Reports are display-only; full native messages, private tool output and reasoning are not mirrored into the browser.
Tool permissions remain in the native chat. Portal text is relayed as the user's response in that same chat;
the agent verifies its scope and records any formal decision required by the workflow.
Brief confirmation still uses the existing fingerprint-bound controls. Dispatch does not itself record approvals.

## Setup

The repository includes `scenario-chat-0.4.3.vsix` alongside the bridge source.
It is not an automatically installed Marketplace dependency.
Cloning the repository, starting the portal, accepting recommended extensions or running the system-tools
installer does **not** install it. A passing System tool check does not verify bridge installation or activation.
Initial `code chat` handoff can work without it; existing-chat navigation, brief confirmation,
saved brief changes and portal messages require it.

Use VS Code **1.143+** and a trusted local Windows workspace.
The documented path is not a WSL, Remote SSH, container or browser-only editor setup.
In the VS Code window containing this repository, run **Extensions: Install from VSIX** and select
`tools\vscode-chat-bridge\scenario-chat-0.4.3.vsix`.
Install into the same local VS Code profile that owns the existing scenario conversation.
Run **Developer: Restart Extension Host**, or **Developer: Reload Window** if activation still has not occurred.
Keep the repository open and trusted. Review browser/editor permission prompts for extension URIs yourself.
The portal does not approve these prompts or treat a missing acknowledgement as a successful reopen.

Maintainers rebuilding the VSIX after changing bridge source need Node.js/npm/npx.
Packaging downloads the packaging tool and needs network access; follow organization policy for local extensions.
From the repository root in PowerShell:

```powershell
code --version
node --version
npm --version
Push-Location .\tools\vscode-chat-bridge
npx --yes @vscode/vsce package --no-dependencies --skip-license
Pop-Location
```

Stop if packaging fails; resolve the reported dependency, network or policy error before installing a rebuilt package.

### Verify installation and delivery

1. In that window's Extensions view, search `@id:fbcbuilder.scenario-chat`.
   Confirm **FBC Builder Scenario Chat**, version **0.4.3**, is installed and enabled in the current profile.
   The former publisher's extension is not a substitute.
1. Optionally check installation from PowerShell:

   ```powershell
   code --list-extensions --show-versions | Select-String '^fbcbuilder\.scenario-chat@'
   ```

   Expected output is `fbcbuilder.scenario-chat@0.4.3`.
   For a named profile, add `--profile "Your profile name"` to the `code` command.
   This checks installation, not activation or successful delivery; the editor window is authoritative.
1. For a scenario with an existing chat, select **Open scenario chat** in the portal.
   Confirm that the original conversation opens with its retained history.
   This navigation test does not submit a message or approve deployment.

### Troubleshoot a failed bridge action

| Symptom | Check or action |
| --- | --- |
| Extension absent or URI handler unavailable | Install the included VSIX in the intended local editor and profile. |
| VSIX rejected as incompatible | Check `code --version` and the target window's version; use VS Code 1.143+. |
| Installed, but acknowledgement times out | Enable it, restart the extension host, and review URI permission prompts. |
| Wrong editor/window receives the URI | Check the Windows `vscode://` handler and open the trusted repository there. |
| Workspace/trust error | Open the exact repository used by the portal and review Workspace Trust yourself. |
| Missing or ambiguous conversation | Use the association repair below for the known existing chat, not a new chat. |
| Delivery unknown after a send | Inspect the original conversation before retrying; the message may have arrived. |

A missing acknowledgement alone does not prove that the extension is uninstalled.
If installation and the navigation test still fail, collect the exact portal error, VS Code version,
bridge version/current profile and relevant **Output > Log (Extension Host)** error.
Do not share tokens, credentials or private conversation content, disable security controls,
delete session state or repeatedly resend an uncertain message.

Select **Open scenario chat** in the portal. No Copy Link or paste step is required.
The portal's [session association helper](../../scripts/scenario_chat.py) matches the exact original handoff,
workspace and native editor/SDK identities. New launches include a unique trace ID.
Older duplicate handoffs use successful scenario progress reports to identify the latest continuation.
The association and its evidence persist in the scenario's `chat-sessions.json`.
Native links identify the AHP backend (`agent-host-session://ahp-session/<editorSessionId>`), not the
SDK session ID or the Copilot provider label. Older automatically generated `copilot` links are repaired
in place after verifying the same workspace and SDK identity; manually linked conversations are left unchanged.
Titles are not used, and editor databases are opened read-only for identity fields, not conversation messages.
On Windows, the portal uses the registered editor protocol directly and waits for a native acknowledgement.

**FBC Builder: Link Existing Chat to Scenario** remains an optional advanced repair command, not normal portal flow.
It accepts only native `agent-host-session://` links. Missing or ambiguous history is an explicit error;
the bridge never invents an association or creates a replacement conversation.

## Continuation

The portal sends an extension URI containing the workspace, scenario slug, phase and a unique request ID.
The extension accepts only the currently open trusted repository, loads the saved session link and uses
the native workbench session-link opener to reopen it. A local receipt acknowledges completion or failure.
The portal never falls back to a new chat when the bridge is missing or reopening fails.

**Confirm brief** and **Save changes** use the separate `/continue` action.
The bridge verifies the exact saved response/request ID and reviewed brief fingerprint, reopens the existing
scenario chat as an editor using `_workbench.open` with `sideBySide`, waits for the chat-tab API to update,
and uses the installed editor's native `workbench.action.chat.submit` command with `inputValue`.
Opening a session link without an explicit editor target prefers the sidebar and is not sufficient for this guard.
Passing `TextDocumentShowOptions` to `vscode.open` bypasses session-link handling and incorrectly opens a text file.
The bridge checks for the native opener command and fails explicitly when it is unavailable.
This is the VS Code 1.143 submit contract, not the sidebar `chat.open` command, which could target another chat.
The existing custom agent, model and permissions are retained.
Fingerprints match the portal's Python text reads: remove the UTF-8 BOM and normalize CRLF/CR to LF before SHA-256.
Line-ending changes alone do not invalidate a reviewed brief; changes to its text still do.
Version 0.2.3 or later is required for Windows-compatible fingerprints and native session-link editor targeting.
After upgrading, run **Developer: Restart Extension Host** in the HackBuilder window to activate it.
The portal checks the running version, which can differ from the installed version.
The fixed message resumes the normal scenario workflow on confirmation, or scoping-only revision on changes;
it never includes arbitrary portal-supplied executable commands.
An active native chat editor is required. A per-request ledger prevents replay; ambiguous dispatches are not resent.
Confirmation and retries use the same **Confirm brief** control; the portal does not expose a separate Continue button.
A dispatch receipt acknowledges only the editor command, not agent execution or completion.
Actual progress still comes from the scenario agent's reports. Azure/deployment and suitability gates are unchanged.

Links are stored under the scenario's local portal state, not the reference or exported learner materials.
Initialized multi-agent workflows retain the conductor chat for reference and delegated composition reports.
Legacy reference and manually opened composition chats remain separate with their original history.
The portal exposes only one scenario-chat navigation action.
If a saved link must be corrected, use the editor linking command; the portal never offers a replacement chat.
History and session-only permissions are not copied. Existing approvals remain subject to their actual scope.

## Validation

Run `npm test` in this folder. Tests mock the editor API; reopening a real chat additionally requires
associating an existing supported chat and checking that the editor displays its retained history.
Run `python -m unittest scripts.tests.test_scenario_chat scripts.tests.test_portal_visualizer`
from the repository root to test discovery, persisted tracing and portal routing.
