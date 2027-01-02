# Deployment templates by pattern

`deployment-index.json` holds this map for scripts. Use `python scripts/plan.py <IDs>` to merge several patterns into one plan. Every pattern and combination has a parameter file in `reusable templates/pattern-deployments/`; `python scripts/pattern_templates.py apply <slug>` sets a scenario's switches from its build sheet.

38 of the 42 pages need no new Azure resource: the existing base, its switches and the roles in `pattern-access.bicep` are enough. The other 4 (P14, P15, E5, L4) need one small module each.

| Base | Template | Use it when |
| --- | --- | --- |
| `app` | `reusable templates/azure-foundation/infra/main.bicep` | The hack has the shared web app. This is the default. |
| `agents` | `reusable templates/azure-foundation/infra/agents.bicep` | Learners build agents only. No web app. |

## Modules

| Module | Status | What it adds |
| --- | --- | --- |
| `pattern-access.bicep` | ready | Role assignments that the base does not have yet. Roles only, no new service. |
| `agent-state.bicep` | ready | One private Blob container, agent-state, for work that agents share or must do only once. |
| `event-function.bicep` | ready | Starts an agent when a file arrives. Coach and reference only: Functions are learner-built. |
| `github-identity.bicep` | ready | Lets a GitHub workflow test and publish an agent without a stored secret. |
| `cosmos-state.bicep` | optional | Optional. Only when many agents write to the same record in the same second. |
| `model-gateway.bicep` | optional | Optional. Only when limits or costs per team are the topic of the hack. |

The four ready modules are in `reusable templates/azure-foundation/infra/modules/`, so they travel with the base when a scenario is assembled. `ready` means compiled and allowed by the resource policy; it is not `proven`. The two optional modules are not written; add them to the index when a scenario needs one. Its resource types, roles and check are in the index.

## Patterns

| ID | Pattern | Runs as | Settings | Modules |
| --- | --- | --- | --- | --- |
| P01 | Single-agent tool loop | portal-agent | - | - |
| P02 | Sequential pipeline | hosted-agent | - | access (agentPublisher) |
| P03 | Concurrent review (fan-out and fan-in) | hosted-agent | - | access (agentPublisher) |
| P04 | Routing and triage | hosted-agent | - | access (agentPublisher) |
| P05 | Handoff | hosted-agent | - | access (agentPublisher) |
| P06 | Moderated group chat | hosted-agent | - | access (agentPublisher) |
| P07 | Magentic (managed open-ended work) | hosted-agent | - | access (agentPublisher) |
| P08 | Supervisor with specialists | hosted-agent | - | access (agentPublisher) |
| P09 | Orchestrator and workers | hosted-agent | - | access (agentPublisher) |
| P10 | Planner and executor | hosted-agent | - | access (agentPublisher) |
| P11 | Deterministic loop | hosted-agent | - | access (agentPublisher) |
| P12 | Evaluator and optimizer | hosted-agent | - | access (agentPublisher) |
| P13 | Mixture of agents | hosted-agent | - | access (agentPublisher) |
| P14 | Event-driven agent | function | - | event-function |
| P15 | Blackboard (shared case file) | hosted-agent | - | access (agentPublisher), state |
| P16 | Swarm | hosted-agent | - | access (agentPublisher) |
| P17 | Human in the loop | hosted-agent | - | access (agentPublisher) |
| P18 | Adaptive hybrid | hosted-agent | - | access (agentPublisher) |
| K1 | Knowledge from uploaded files | portal-agent | - | - |
| K2 | RAG with Azure Storage and an Azure AI Search index | search-index | includeSearch | access (searchModelAccess) |
| K3 | RAG with Azure Storage and a knowledge base (agentic retrieval) | search-index | includeSearch | access (searchModelAccess) |
| K4 | Keep the knowledge current | search-index | includeSearch | access (searchModelAccess) |
| K5 | Show people only what they may see | search-index | includeSearch | access (searchModelAccess) |
| M1 | Conversation memory | portal-agent | - | - |
| M2 | Long-term memory for each user (preview) | portal-agent | - | access (projectModelAccess) |
| M3 | Memory for a hosted agent (preview) | hosted-agent | - | access (agentPublisher, projectModelAccess) |
| T1 | See what the agent did, in the portal | settings-only | - | - |
| T2 | Trace your own code and workflows | settings-only | - | - |
| T3 | Ask questions about agent behavior | settings-only | - | - |
| E1 | Test saved chat histories | test-run | - | - |
| E2 | Test real conversations after release | test-run | - | access (projectModelAccess, traceAccess) |
| E3 | Test with simulated users | test-run | - | - |
| E4 | Turn real runs into test cases | test-run | - | access (traceAccess) |
| E5 | Release gate: replay chat histories against a new version | workflow | - | github-identity |
| L1 | Capture feedback on answers | settings-only | - | - |
| L2 | Find repeated problems | test-run | - | access (projectModelAccess, traceAccess) |
| L3 | Let Foundry draft and test a fix | test-run | - | - |
| L4 | Update the agent from feedback, with review | workflow | - | access (traceAccess), github-identity |
| B1 | Project, model and roles | settings-only | - | access (projectModelAccess) |
| B2 | Build an agent in the portal | portal-agent | - | - |
| B3 | Host a multi-agent pattern in Foundry | hosted-agent | - | access (agentPublisher) |
| B4 | Pin the version that people use | settings-only | - | - |

## Rules for new templates

1. Extend the base. Never copy it.
2. One parameter file per pattern and per combination, with the names in the index. It holds switches only.
3. Compile every file, then run `scripts/resource_policy.py` on the result. Both must pass before the status changes to `ready`.
4. Managed identity and roles only. No keys, no private networking.
5. Learner files never contain agent instructions or expected answers.
6. `ready` means compiled and allowed. `proven` means it was also deployed and passed the page's test.
