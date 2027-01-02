# Pattern deployment templates

One parameter file for each pattern (`P01.json` to `B4.json`) and each combination (`C1.json` to `C9.json`), named as in
`deployment-index.json` in the `foundry-agent-patterns` skill. A pattern's template is the existing base plus these
switches. Nothing is copied.

| Base | Template | Use it when |
| --- | --- | --- |
| `app` | `reusable templates/azure-foundation/infra/main.bicep` | The hack has the shared web app (default) |
| `agents` | `reusable templates/azure-foundation/infra/agents.bicep` | Learners build agents only |

The coach entry points (`coach.bicep`, `coach-agents.bicep`) pass the same switches through, so the learner and coach
exports built by `package_skillable.py` carry them.

## Switches

The files hold switches only. Each is a parameter of the base:

| Switch | Effect |
| --- | --- |
| `includeSearch` | AI Search Basic and its project connection (K2 to K5) |
| `patternAccess` | Role assignments from `modules/pattern-access.bicep`: `agentPublisher`, `projectModelAccess`, `searchModelAccess`, `foundrySearchAccess`, `traceAccess` |
| `includeAgentState` | Private `agent-state` Blob container (`modules/agent-state.bicep`, P15) |
| `includeEventFunction` | Event Grid topic and an FC1 Function (`modules/event-function.bicep`, P14). Coach and reference only |
| `createEventSubscription` | Second run only, after the function code is deployed |
| `includeGithubIdentity`, `githubMonitoringAccess` | Managed identity with a federated GitHub credential (`modules/github-identity.bicep`, E5 and L4) |

Not in a file, because only the scenario knows them: `githubRepository` (owner/name, required with
`includeGithubIdentity`; the module refuses an empty value), `githubBranch`, `foundryAgentName` and `agentVersion`.

Learner exports refuse `includeEventFunction` and `createEventSubscription`: Functions are learner-built resources in the
resource policy. The modules are in `reusable templates/azure-foundation/infra/modules/` so that they travel with the
base when a scenario is assembled.

## Use

```text
python scripts\build_sheet.py <slug>                 the lookup, once; names the patterns
python scripts\pattern_templates.py apply <slug>     sets the switch defaults in infra\main.bicep and infra\coach.bicep
python scripts\pattern_templates.py check            compiles everything and runs the resource policy
```

`check --mark-ready` sets `status` to `ready` in the index after every file compiles and passes
`scripts\resource_policy.py`. `proven` means a real deployment also passed the page's test; only a person who ran that
test sets it.

## Not created

`cosmos-state` and `model-gateway` stay optional. Write them only when a scenario needs them, then add them to the index.
