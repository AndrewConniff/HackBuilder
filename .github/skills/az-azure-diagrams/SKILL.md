---
name: az-azure-diagrams
description: >
  Use when generating architecture or runtime diagrams, or an explicitly
  requested standalone Azure diagram. Uses the existing Python diagram library
  and references directly; no diagrammer agent or extra orchestration pass.
---

# Architecture and runtime diagrams

1. Read requirements and the completed architecture. Inspect existing IaC read-only when adapting or repairing
   an existing reference, but do not require new implementation before completing design diagrams.
   Apply Python and Markdown instructions and consolidated diagram patterns.
1. Inspect this skill's existing scripts/references before creating a new source.
1. Generate `03-architect-diagram.png` and `04-runtime-diagram.png` with matching
   Python sources, labeled identity/data paths and resource boundaries.
   For private workloads, show the operator's browser/CLI host and Bastion/VPN entry separately from automation
   and app-to-service traffic. Apply the [management-access contract](
   ../hack-builder-workflow/SKILL.md#private-workload-management-access); do not imply Bastion connects local hooks.
   Standalone requests may use a user-specified filename and scope.
1. Before infrastructure or application implementation, verify generation, readability and agreement with the
   documented design; embed images with meaningful alt text and report diagrams completed. This is design
   completion, not proof of implementation or deployment. If the design is blocked, report the blocker.
1. During later local validation, compare diagrams with actual implementation and correct material differences.
   Reopen and update the affected design and diagrams before implementing a material architecture change.

Use [preserved diagram patterns](./references/historical-diagrammer.md)
as technical reference only. Its retired tools, agent roles and handoffs do not
authorize delegation. The scenario orchestrator performs this procedure directly
under the [workflow contract](../hack-builder-workflow/SKILL.md).
