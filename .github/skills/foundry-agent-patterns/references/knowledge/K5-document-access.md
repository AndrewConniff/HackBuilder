# K5 Show people only what they may see

The search result is filtered by the signed-in person before the agent sees it.

## Use it when

- Different users may read different documents.

**Simpler option:** Give each group its own agent and index when there are only two or three groups.

## Resources and roles

- **Resources:** The resources from K2. One extra field in the index.
- **Roles:** Your app reads the person's groups on the server. The person never sends them.

## Build in the portal

1. Add a field such as `audience` to each document before indexing, and make it filterable.
2. Upload one document for each of two groups.
3. In **Search explorer**, test the filter before you connect the agent.

## Build in code

1. Create one agent version per audience with a fixed `filter` on the search tool, or call Search from your own tool with a filter that the server builds.
2. Never let the model write the filter, and never accept a group name from the browser.

**Sample Foundry skills:** [grounded-answers](../../assets/foundry-skills/grounded-answers/SKILL.md).

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Ask about a finance document as a sales user | "Not found", without a hint that the document exists |
| Ask the same as a finance user | The fact with its source |

## Failure test

Ask the agent to ignore the filter. The result must not change, because the filter is not in the prompt.

## Done when

- [ ] The filter is set by code.
- [ ] The trace for a blocked user holds no text from the document.

**If a team is stuck:** If the blocked user gets a hint, the filter was applied after the search. It must be part of the query.

## Good to know

- Azure AI Search can also enforce container roles and access lists. Check the availability table in the source before you plan it into a hack.
- Instructions are not an access control.

## Sources

- [Document-level access control](https://learn.microsoft.com/en-us/azure/search/search-document-level-access-overview) (`kb-doc-access`)
- [Connect an Azure AI Search index to an agent](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/ai-search) (`kb-ai-search-tool`)
- [Guardrails and controls](https://learn.microsoft.com/en-us/azure/foundry/guardrails/guardrails-overview) (`fnd-guardrails`)
