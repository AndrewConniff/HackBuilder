---
name: az-azure-diagrams
description: >
  Use when generating architecture or runtime diagrams, or an explicitly
  requested standalone Azure diagram. Uses the existing Python diagram library
  and references in the bounded az-04-diagrams task or a standalone diagram request.
---

# Architecture and runtime diagrams

Follow the [delegation contract](../hack-builder-workflow/references/delegation-contract.md).
Own only contracted diagram outputs; return generation/design checks to the conductor without shared progress writes.
Apply the [reusable support and creation contract](
../hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract).

1. Read requirements and the completed architecture. Inspect existing IaC read-only when adapting or repairing
   an existing reference, but do not require new implementation before completing design diagrams.
   Apply Python and Markdown instructions and consolidated diagram patterns.
1. Inspect this skill's existing scripts/references before creating a new source.
   For a fitting Foundry business-app request path, adapt the
   [parameterized Foundry presets](../../../reusable%20templates/foundry-diagrams/README.md)
   before laying out new diagrams. They are partial design sources, not deployed evidence or a complete
   architecture; add the actual selected resources, operator paths, model and monitoring.
   The assembled preset uses one shared `diagram-source/render.py` for both PNGs.
   Adapt and return that source with the images; do not duplicate its implementation solely to create two scripts.
1. Generate `03-architect-diagram.png` and `04-runtime-diagram.png` with matching
   Python sources, labeled identity/data paths and resource boundaries.
   For private workloads, show the operator's browser/CLI host and Bastion/VPN entry separately from automation
   and app-to-service traffic. Apply the [management-access contract](
   ../hack-builder-workflow/SKILL.md#private-workload-management-access); do not imply Bastion connects local hooks.
   Standalone requests may use a user-specified filename and scope.
1. Before live-validation/review, verify generation, readability and agreement with the
   documented design; embed images with meaningful alt text and report diagrams completed. This is design
   completion, not proof of implementation or deployment. If the design is blocked, report the blocker.
1. Compare diagrams with actual implementation and correct material differences before live-validation/review.
   Architecture completion unlocks Bicep/application independently; PNG rendering is not an implementation gate.
   Repair material architecture changes before affected implementation, then reconcile both final diagrams.

Use [preserved diagram patterns](./references/historical-diagrammer.md)
as technical reference only. Its retired tools, agent roles and handoffs do not
authorize nested delegation. The diagram specialist performs its bounded task
under the [workflow contract](../hack-builder-workflow/SKILL.md).
