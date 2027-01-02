# Choose a pattern

Start with P01. Move on only when a test shows that it is not enough, or when the brief asks for one of these:

| The brief says | Pattern |
| --- | --- |
| Answer questions, look things up | [P01 Single agent](orchestration/P01-single-agent.md) |
| First this, then that, then that | [P02 Sequential](orchestration/P02-sequential.md) |
| Look at it from several sides at once | [P03 Concurrent](orchestration/P03-concurrent.md) |
| Different types of requests go to different teams | [P04 Routing](orchestration/P04-routing.md) |
| The responsible team changes during the chat | [P05 Handoff](orchestration/P05-handoff.md) |
| Discuss it and agree, with objections on record | [P06 Group chat](orchestration/P06-group-chat.md) |
| Investigate, we do not know the steps | [P07 Magentic](orchestration/P07-magentic.md) |
| One contact, several areas of knowledge behind it | [P08 Supervisor](orchestration/P08-supervisor.md) |
| Process all of these, however many there are | [P09 Orchestrator and workers](orchestration/P09-orchestrator-workers.md) |
| Show me the plan before you do it | [P10 Planner and executor](orchestration/P10-planner-executor.md) |
| It must add up, or match a format | [P11 Deterministic loop](orchestration/P11-deterministic-loop.md) |
| It must read well and be supported | [P12 Evaluator and optimizer](orchestration/P12-evaluator-optimizer.md) |
| This answer is worth extra cost | [P13 Mixture of agents](orchestration/P13-mixture-of-agents.md) |
| When a file arrives, or every morning | [P14 Event-driven](orchestration/P14-event-driven.md) |
| Several agents build one case file | [P15 Blackboard](orchestration/P15-blackboard.md) |
| Agents organize themselves | [P16 Swarm](orchestration/P16-swarm.md) |
| Someone must approve it | [P17 Human in the loop](orchestration/P17-human-approval.md) |
| One front door for very different requests | [P18 Adaptive hybrid](orchestration/P18-hybrid.md) |

## Choose the knowledge

| Situation | Page |
| --- | --- |
| A few files that do not change | [K1](knowledge/K1-uploaded-files.md) |
| Files in Azure Storage that change | [K2](knowledge/K2-blob-search-index.md), with [K4](knowledge/K4-refresh-and-delete.md) |
| Questions with several parts, or several sources | [K3](knowledge/K3-blob-knowledge-base.md) |
| People may see different documents | Add [K5](knowledge/K5-document-access.md) |
| Totals and counts | Code or a data tool, never search |

## Ready-made combinations

Each row is a complete architecture. All of them also use B1, T1 and B4. "Base" means the Foundry resource and project,
one chat model, Application Insights with Log Analytics, and a managed identity.

| ID | Combination | Patterns | Azure resources besides the base | Fits |
| --- | --- | --- | --- | --- |
| C1 | Grounded assistant | P01, K1, M1 | None | A first hack, one team, 3 hours |
| C2 | Policy and case assistant | P01, K2, K4, L1 | Storage, AI Search Basic, embedding model | Policy, service desk, field manuals |
| C3 | Case desk | P04, P08, K2, P17 | Storage, AI Search Basic, embedding model, Container Apps | Claims, billing, customer service |
| C4 | Document pipeline | P14, P02, P11, P17 | Storage, Event Grid, Functions FC1 | Invoices, applications, inspection reports |
| C5 | Evidence review | P03, P12, P15 | Storage, Container Apps | Audit, risk, bids, clinical or legal review by people |
| C6 | Batch check | P09, P11 | Storage, Container Apps | Many records or documents at once |
| C7 | Planned work | P10, P17, K3 | Storage, AI Search Basic, embedding model, Container Apps | Maintenance, onboarding, field service |
| C8 | Personal assistant | P01, K2, M1, M2 | Storage, AI Search Basic, embedding model | Sales, advisers, returning staff |
| C9 | Improving agent | Any of these, E1, E5, L1, L2, L4 | GitHub Free | The last challenge of a hack, or after it |

Do not combine more than three P patterns in a three-hour hack, unless the starter app already contains one of them. Do not
choose P07, P13 or P16 unless the brief is about comparing agent designs: they cost the most and are the hardest to explain.

## Check before you commit

- Can one agent with good instructions and one source do it? Then use P01.
- Does each extra agent have its own data, rule or owner? If not, remove it.
- Is there a limit in code for calls, turns, time and money?
- Who approves a change, and what happens when that person says no?
- What does the user see when a source, tool or agent fails?
- Is the region supported? Memory and routines are not available everywhere.
