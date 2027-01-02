# Foundry diagram layouts

Two reusable request-path layouts, generated with the existing Python `diagrams` library and Graphviz.
They are design presets, not discovered infrastructure, a deployment receipt or a complete scenario architecture.

```powershell
python "reusable templates\foundry-diagrams\render.py" --output "<existing-or-new-folder>" `
  --title "<scenario title>"
```

The parent folder must exist. Existing diagram PNGs are not replaced.
The shared `render.py` source produces `03-architect-diagram.png` and `04-runtime-diagram.png`.
It separates demo application sign-in, operator initialization and runtime managed-identity traffic.
No Azure command, sign-in or resource query runs.

## Adapt before use

Start with this smallest business-app request path, not an old API Management/private-network example.
Use the [current resource policy][policy]: Consumption Container Apps, Foundry resource/direct child project,
private Blob containers and scoped managed identity. This subset does not prescribe additional services.
Add the selected model, build/publishing, required monitoring, operator administration and any scenario-specific
tools/boundaries to the approved design's actual diagrams. Never imply that the partial foundation already
supplies those components or that Blob privacy means network isolation.
Review labels, identity/data paths and failures against the actual implementation; do not copy PNGs unchanged.
Use the existing diagram-purpose environment, not every deployment workstation.

## Connected application contract

The [business app][app] uses Razor/local accounts and reads only its participant-visible JSON service.
Its authenticated, antiforgery-protected agent page submits a question plus those synthetic records to the
existing named Foundry agent through the [canonical HTTP adapter][adapter].
Missing configuration is visible and disables invocation; no response is simulated.
Hosted calls use the app's managed identity; explicit local development uses the operator's Azure CLI credential.
The local component tests use narrow HTTP/credential doubles, not an emulated Azure security stack.
The assembly helper copies selected sources and maps allowlisted deployment outputs only; it performs no cloud setup.

[policy]: ../../.github/skills/hack-builder-workflow/references/allowed-azure-resources.md
[app]: ../dotnet-hack-app/README.md
[adapter]: ../foundry-invocation/README.md
