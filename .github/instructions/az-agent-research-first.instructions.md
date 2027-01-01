---
description: "Evidence-first implementation with bounded research and reuse across FBC Builder phases"
applyTo: "**/*.agent.md, **/generated-scenarios/**/*.md, **/.github/skills/**/SKILL.md"
---

# Evidence-first implementation

Before changing artifacts, inspect required inputs, relevant existing patterns,
the applicable output template and technical standards. Query current official
Microsoft documentation for new or changed Azure decisions; verify live
subscription capacity before deployment. Never guess SDKs, models or quotas.

## Reuse and scope

- Read only the skill sections/references needed for the assigned task.
- Reuse dated evidence from the preceding step when its inputs are unchanged.
  Research unresolved questions, not the entire scenario again at each step.
- Record sources, timestamps, decisions and rejected alternatives in their
  owning artifact so subsequent steps can consume them.
- A documentation/customization edit does not require Azure login or a new
  scenario deployment. Local technical scenario generation requires current public service
  evidence; subscription quota/capacity evidence is required before authorized deployment,
  not before provisional local design.
- The conductor delegates bounded native specialist tasks using existing skills and the
  [delegation contract](../skills/hack-builder-workflow/references/delegation-contract.md).
  Specialists do not delegate or launch CLI workers. Reuse returned dated evidence rather than repeating research.
  Do not turn historical skill references into active agent definitions or handoff instructions.
- The independent M365 builder follows its own skill directly, without specialist delegation or Azure phase execution.
- When required context is missing, report the exact gap and obtain the
  necessary decision; do not invent requirements to avoid a checkpoint.

## New challenge builders

When adding a platform, format, agent or skill that authors FBC Builder
challenges, make its authoring entry point explicitly link to and instruct the
author to apply the [shared challenge authoring standard](
../skills/hack-builder-workflow/references/challenge-authoring.md).
If a skill can be invoked independently, put the instruction in that skill;
do not rely only on an agent or another builder loading it. Keep platform-specific
instructions, audience boundaries and existing approval rules in their owning
workflow. Do not copy Foundry-specific gates into an unrelated platform.

## Workflow and failure boundaries

Read the [workflow contract](../skills/hack-builder-workflow/SKILL.md) for Azure/Foundry hack
work. Never create Foundry challenge plans or packages before explicit scenario approval.
The conductor owns the fixed DAG, shared progress, result integration and user decisions.
Specialists own contracted components; composition owns approved-reference authoring only.
Bicep/application may run in parallel after architecture completes with disjoint files.
Apply the [reusable support and creation contract](
../skills/hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract).
The conductor owns Creation review under `local-validation`; both diagrams finish before live-validation/review.
No mandatory local scenario-test, SDK/Docker/Checkov gate is added by evidence-first research.
The conductor serializes shared azure.yaml/progress writes and reopens only affected stale components.
Complete imported input has exactly three normal approval gates: Azure deployment scope, functional scenario
suitability and GitHub publication. No routine brief/architecture/challenge approval is required.
Actual missing requirements, policy conflicts and permissions still block affected work.
After actual suitability approval, composition runs automatically as a subagent in the same orchestrator conversation.
Agent reports and local structural checks are audit claims, not proof of native invocation or runtime acceptance.

Persist completed work and its validation before returning. Report material
blockers promptly. Deployment is required to prove the reference scenario, but
never bypass authentication, authorization, policy or failed preflight gates.
Record failures honestly, ask for the needed decision, and do not label an
undeployed or failing scenario as complete.
