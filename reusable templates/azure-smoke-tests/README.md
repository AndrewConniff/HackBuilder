# Small Azure smoke checks

A deliberately narrow starting set, not a subscription audit or a replacement for scenario acceptance.
The script defaults to **planned, not run** and does not sign in, change defaults, install tools, upload data,
provision resources or grant permissions.

Copy `settings.example.json` into the target reference and replace targets with actual deployment outputs.
Choose a protected data/action route, never the login page or homepage.

```powershell
python "reusable templates\azure-smoke-tests\smoke.py" --config "<scenario-settings.json>"
```

Only with existing exact-target read authorization, from the approved execution host:

```powershell
python "reusable templates\azure-smoke-tests\smoke.py" --config "<scenario-settings.json>" --execute
```

Checks:

- Storage anonymous/shared-key settings and minimum TLS.
- An actual private container read with the operator's Entra identity.
- Metadata read for one nonempty, named scenario blob; no dataset contents are printed.
- Anonymous rejection on one protected app route. Redirects are not followed.

Each failed command, timeout, malformed result or unexpected response remains a failure with a nonzero exit.
These checks do **not** prove Blob content correctness, full deployer write/manage access, runtime managed identity,
Foundry invocation, grounding, tools or usable app login. An anonymous denial is not proof of the allowed path.
Add the scenario's real positive app/agent action, observable business output and negative case to its existing tests.
Check workload Blob/Foundry access through that application identity in Azure, not the operator's CLI identity.
Do not turn this script's output into a passing `scenario-validation.json`.

Dependencies: Python standard library and already-authenticated Azure CLI on the selected Azure-reachable host.
No local storage emulator, Docker or identity server. Use the existing [purpose profiles][prerequisites].
Reuse the [policy][policy], [foundation][foundation], [invocation adapter][invocation] and
[loader][loader] only where the incoming scope requires them.

[prerequisites]: ../../PREREQUISITES.md
[policy]: ../../.github/skills/hack-builder-workflow/references/allowed-azure-resources.md
[foundation]: ../azure-foundation/README.md
[invocation]: ../foundry-invocation/README.md
[loader]: ../synthetic-data-loader/README.md
