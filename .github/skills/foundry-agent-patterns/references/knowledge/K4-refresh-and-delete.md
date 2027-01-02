# K4 Keep the knowledge current

New, changed and deleted files reach the agent without rebuilding the index.

## Use it when

- Files change during or after the hack.
- A removed document must stop appearing in answers.

**Simpler option:** Rebuild the vector store by hand if the files change once.

## Resources and roles

- **Resources:** The resources from K2 or K3. No new service.
- **Roles:** You: Storage Account Contributor to change soft delete. Search Service Contributor to change the indexer.

## Build in the portal

1. In the Storage account, open **Data protection** and turn on soft delete for blobs. Set the days much longer than the indexer interval, for example 7 days for an hourly run.
2. Keep blob versioning off. Deletion tracking does not work with it.
3. In the import wizard, select **Enable deletion tracking** and **Native blob soft delete**. Do this before the first run.
4. Open the indexer and set a schedule, for example every hour. During a hack, use **Run** instead of waiting.
5. Upload one new file, run the indexer, and ask about it. Delete it, run the indexer, and ask again.

## Build in code

1. Upload with the Storage steps in `sto-upload-python`, then run the indexer.
2. To react to each new file at once, combine this page with P14.

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Ask about a file added one run ago | The new fact |
| Ask about a file deleted one run ago | "Not found" |

## Failure test

Delete a file without deletion tracking. Its answer stays. This shows the team why the setting matters.

## Done when

- [ ] A new file is found after one run.
- [ ] A deleted file is gone after one run.

**If a team is stuck:** If deleted files still appear, tracking was turned on after the first run. Reset the indexer and run it again, or rebuild the index.

## Good to know

- File search stores (K1) do not follow Storage. Remove the file from the vector store yourself.
- A restored file is indexed again only after its content or metadata changes.

## Sources

- [Changed and deleted blobs](https://learn.microsoft.com/en-us/azure/search/search-how-to-index-azure-blob-changed-deleted) (`kb-changed-deleted`)
- [Blob indexer](https://learn.microsoft.com/en-us/azure/search/search-how-to-index-azure-blob-storage) (`kb-blob-indexer`)
- [Upload blobs with Python](https://learn.microsoft.com/en-us/azure/storage/blobs/storage-quickstart-blobs-python) (`sto-upload-python`)
