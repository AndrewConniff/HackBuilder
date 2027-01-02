# P15 Blackboard (shared case file)

Agents add findings to one shared file, and nobody overwrites anyone else.

## Use it when

- Several agents build one picture over time.
- People want to see who added what, and when.

**Simpler option:** Use P02 when each agent needs only the result of the one before.

## Resources and roles

- **Resources:** Foundry project, one chat model, the scenario's Storage account. Use Cosmos DB only if many agents write at the same second.
- **Roles:** App identity: Storage Blob Data Contributor on the state container.

## Build in the portal

1. Do B2 for `finder`, `checker` and `closer`.
2. Create the state container in the scenario's Storage account.
3. Run the starter with `AGENT_SOURCE=portal`.

## Build in code

Starter: [`p15_blackboard.py`](../../assets/starters/p15_blackboard.py)

1. Set `STATE_ACCOUNT_URL` and `STATE_CONTAINER`.
2. Run `python p15_blackboard.py "Decide whether REC-1042 is a duplicate charge."`.
3. Open `boards/REC-1042.json` and read the entries.

## Agent instructions

`finder`:

```text
Read the board. Add one new fact from the case with its source. If you have nothing new, write NOTHING NEW. Never repeat an entry.
```

`checker`:

```text
Read the board. Raise one question that no entry answers, or point to two entries that conflict. Otherwise write NOTHING NEW.
```

`closer`:

```text
Read the board. State the decision that the facts support, the entry numbers behind it, and what is still open. Do not decide if a question is unanswered.
```

**Sample Foundry skills:** [evidence-review](../../assets/foundry-skills/evidence-review/SKILL.md).

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Decide whether REC-1042 is a duplicate charge. | A board with facts, a question and a decision |
| Run two copies at the same time | All entries from both are kept |

## Failure test

Write with an old version tag. Storage must refuse it (error 412), and the starter must read again and add its entry.

## Done when

- [ ] Entries are added, never edited.
- [ ] Each entry has an author, a source and a time.
- [ ] Parallel writers lose nothing.

**If a team is stuck:** Missing entries mean that something wrote without the version check. All writes must go through `Board.add`.

## Sources

- [Manage concurrency in Blob Storage](https://learn.microsoft.com/en-us/azure/storage/blobs/concurrency-manage) (`sto-concurrency`)
- [BlobClient for Python: conditional writes](https://learn.microsoft.com/en-us/python/api/azure-storage-blob/azure.storage.blob.blobclient) (`sto-blob-client`)
- [Cosmos DB optimistic concurrency](https://learn.microsoft.com/en-us/azure/cosmos-db/database-transactions-optimistic-concurrency) (`st-cosmos-concurrency`)
- [Shared workflow state](https://learn.microsoft.com/en-us/agent-framework/concepts/workflows/state) (`af-state`)
- [Multi-agent patterns](https://learn.microsoft.com/en-us/agents/architecture/multi-agent-patterns) (`arc-multi-agent`)
- Enterprise Agentic System Patterns 2026 (PDF), pages 47-49
