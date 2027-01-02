# E4 Turn real runs into test cases

Pick good and bad runs from the traces and keep them as a dataset.

## Use it when

- Real problems were found and must not come back.

**Simpler option:** Copy one conversation into the E5 file by hand.

## Resources and roles

- **Resources:** The Application Insights resource from T1.
- **Roles:** You: Foundry User. Project identity: Reader on Application Insights.

## Build in the portal

1. Open the agent, then **Traces**. Filter the list, select the runs and select **Add to dataset**.
2. For a larger set, open **Data Generation**, select **Create dataset** > **From traces**, choose the agent, **Evaluation** and the date range, and set the maximum number of samples.
3. Open the **Data** tab and read the rows. Remove personal data and duplicates.
4. Start an evaluation from the finished job.

## Build in code

1. Use the code in `evl-traces-dataset` if this must run on a schedule. It needs version 2.8.0 or later of the Foundry SDK.

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Select five runs, two of them bad | A dataset with five rows |

## Failure test

Look for a name or an address in the rows. If there is one, remove it before the dataset is shared.

## Done when

- [ ] The dataset holds at least one real failure.
- [ ] No personal data is left.

**If a team is stuck:** If no runs appear, the project identity has no Reader role on Application Insights.

## Good to know

- Up to 1,000 rows per job.
- Foundry removes private content from the rows by default. Still read them before you share them.

## Sources

- [Turn traces into evaluation datasets](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/traces-to-dataset) (`evl-traces-dataset`)
- [Evaluation datasets](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/evaluation-datasets) (`evl-datasets`)
- [Set up tracing](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/trace-agent-setup) (`trc-setup`)
