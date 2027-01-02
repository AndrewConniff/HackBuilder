# Lines to add to az-01-conductor.agent.md

Paste the first block under `## Start or resume`, and the second into the fast-build table. Nothing else changes.

```markdown
For a new scenario only, start the native `task` agent `az-10-source-check` with the scenario slug in the same turn as
reading the brief, and continue at once. This is the one exception to working alone in the fast build. Do not wait for
it during intake. Read its result before architecture. A `review-needed` result blocks only the patterns it names. If it
failed or is not finished, continue with the stored steps and say which sources are unverified. Never start it on resume,
recovery or adaptation of the same scenario.
```

```markdown
| 1a. Source check, in parallel with step 1 | `task` agent `az-10-source-check` with `<slug>` | 0 (background) |
```
