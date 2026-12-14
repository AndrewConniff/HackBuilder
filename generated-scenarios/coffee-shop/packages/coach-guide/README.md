# Fourth Coffee sales readiness and daily close

Build a Microsoft Foundry agent that supports scoped store readiness and a reviewed daily close.
**180 minutes: 10-minute kickoff + 150-minute build + 20-minute wrap/demo.**

## Scenario

Fourth Coffee sales managers need stores ready to sell tomorrow and a defensible daily margin review.
Help store managers inspect only their own store and the north-area manager compare 001/002, never 003.
Prepare an internal replenishment proposal for human approval and a reviewed managerial close for finance;
do not transmit supplier orders, spend money or post a ledger.

**Business scope:** Hospitality & Travel; businessUnits `["sales"]`. Store managers: Airi Ilves (001),
Hasan Ibrahimov (002), Nino Kapanadze (003); north-area manager: Nemanja Milatovic.
Finance is a reviewed-report recipient only, not a selected unit or implemented login.

## People and business outcome

| Persona | Responsibility | Decision or action |
| --- | --- | --- |
| Store manager | Review one assigned store | Explain readiness and review an internal proposal |
| North-area manager | Compare stores 001/002 | Review scoped evidence and one durable receipt |
| Finance recipient | Receive a reviewed handoff | Read the managerial close; no finance login or posting |

**Core completion:** After Challenge 2, demonstrate an authorized evidence-linked explanation, deterministic
figures, one human-reviewed replay-safe internal proposal, and a denied cross-store request in three minutes.

## Architecture at a glance

The starter contains an isolated empty resource group and local synthetic payloads only. You choose the Foundry
foundation, prompt agent, application boundary, evidence filtering and durable approval component. Business scope
is enforced before protected reads or inference; deterministic code owns money and quantities; the model explains.

## Before you begin

- **Already provided:** Local store snapshots, behavior contract, evaluation probes and team-isolation scaffold.
- **You will build:** Identity-based model access, an agent, scoped evidence and a reviewed internal action.
- **Assumed knowledge:** Basic Azure navigation or SDK use, JSON reading and the difference between read and write.
- **Refresher:** Use [resources.md](resources.md) for verified Foundry, identity and model lifecycle references.

| Term | Meaning in this hack |
| --- | --- |
| Grounding | Supplying an authorized evidence slice and source IDs to the agent |
| Deterministic | Calculated by code so the same evidence produces the same authoritative value |
| Idempotency | Repeating one confirmation returns the same receipt instead of another action |

## Schedule

| Page | Track | Minutes | Outcome |
| --- | --- | --- | --- |
| [Secure Foundation][challenge-0] | Core | 25 | Identity-based model response |
| [Build the MVP][challenge-1] | Core | 30 | First useful agent reply |
| [Complete the Sales Flow][challenge-2] | Core | 40 | Demo-ready scoped decision and reviewed action |
| [Coordinate Evidence][challenge-3] | Optional advanced | 30 | Bounded independent evidence work |
| [Harden & Demo][challenge-4] | Optional advanced | 25 | Failure, recovery and regression evidence |
| **Build total** |  | **150** | Challenge 2 completes the core route |

## Prerequisites

| Requirement | Validation |
| --- | --- |
| Isolated target and identity | Facilitator confirms team access, no pasted keys. |
| Minimum starter | Local synthetic files; no prebuilt agent, app or cloud data service. |
| SDK work when needed | Deterministic access, arithmetic, durable actions and coordination need application code. |

Use the first 10 minutes to inspect the starter, choose roles and review safe action boundaries.
Reserve the last 20 minutes for a three-minute demo per selected team, regression review and debrief.
Choose components from outcomes; no completed solution architecture is supplied.
Low-code agent tests are valid, but do not claim that the portal implements application-level guarantees.

## Attendee orientation

You are building one progressive sales-readiness solution, not reproducing a hidden topology.
Challenge 0 proves access, Challenge 1 ships the first useful agent, and Challenge 2 completes the core demo.
Challenges 3 and 4 are optional advanced work. If time is short, protect the Challenge 2 checkpoint.

Work in pairs when possible: one person traces business evidence and scope while the other implements and tests.
Use local application accounts for any browser experience. Store-manager accounts receive one store; the
north-area account receives 001/002 and must be denied 003. Get participant-only generated credentials from the
facilitator's private team access file. They are not Entra or Azure credentials, and coach credentials are not
shared with participants.

## Security

Use synthetic data and managed identity or DefaultAzureCredential for backend access.
Never paste passwords, session cookies, keys, subscription/tenant identifiers or concrete endpoints into evidence.
Do not infer identity grants from synthetic person names. Use only server-controlled assignments.

## Help and recovery

Use the three progressive hints before guided recovery. Recovery restores a named safe checkpoint, verifies one
retained behavior and states what is still incomplete. Ask a coach before changing identity, scope, shared
resources or destination configuration. Optional advanced work must never damage the complete Challenge 2 demo.

## Resources

Use [resources.md](resources.md) and the [local payloads](Allfiles/README.md).

[challenge-0]: Instructions/hospitality-travel/00-secure-foundation.md
[challenge-1]: Instructions/hospitality-travel/01-build-the-agent.md
[challenge-2]: Instructions/hospitality-travel/02-ground-it.md
[challenge-3]: Instructions/hospitality-travel/03-give-it-tools.md
[challenge-4]: Instructions/hospitality-travel/04-harden-and-demo.md
