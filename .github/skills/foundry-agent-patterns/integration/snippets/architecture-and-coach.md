# Lines to add to the architecture and coach skills

In `az-scenario-architecture/SKILL.md`, in the step that reviews the agentic pattern:

```markdown
Use [foundry-agent-patterns](../foundry-agent-patterns/SKILL.md) for the chosen pattern or combination. Record the page
IDs, for example `P04 + K2 + P17`, in `02-architecture-assessment.md`. Take resources, roles, limits and the failure test
from those pages, then check them against the allowed-resource policy. Do not search for build steps that a page holds.
```

In `skillable-lod-authoring/SKILL.md`, where coach pages are filled:

```markdown
Fill coach pages from the recorded pattern pages with
[coach-guide.md](../foundry-agent-patterns/references/coach-guide.md). Learner pages get goals and links only.
```

# One code change before feedback updates are used

`scripts/fast_build.py` (live check) and the `foundry-invocation` template call the agent by name without a version. Such
calls always get the newest version, so a draft would reach users before review. Add the tested version to both:

```python
body = {"agent_reference": {"type": "agent_reference", "name": agent, "version": version}, "input": test["prompt"]}
```
