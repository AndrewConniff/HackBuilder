# B3 Host a multi-agent pattern in Foundry

Foundry runs the pattern's code and gives it an address, an identity and traces.

## Use it when

- A pattern with more than one agent must run without someone's laptop.

**Simpler option:** Run the starter from the scenario's Container App if it already exists.

## Resources and roles

- **Resources:** The project from B1. Foundry builds and runs the code. A container registry is not needed with the code option.
- **Roles:** You: Foundry Project Manager on the project.

## Build in the portal

1. Deploy from the terminal. Then open the agent under **Build** > **Agents** to chat with it and see its traces.

## Build in code

Starter: [`host.py`](../../assets/starters/host.py)

1. In an empty folder, run `azd ai agent init --template "https://github.com/microsoft-foundry/foundry-samples/blob/main/samples/python/hosted-agents/agent-framework/responses/01-basic/azure.yaml" --deploy-mode code --src . --model-deployment <deployment name>`.
2. Copy `host.py`, `common.py` and the pattern's file into the folder that holds the sample's `main.py`. In `azure.yaml`, set the entry point to `host.py`.
3. In `azure.yaml`, add `PATTERN: <file name without .py>` to `env`, and check that `PYTHONNOUSERSITE: "1"` is there. Do not add names that start with `FOUNDRY_`, because Foundry sets them itself.
4. Add the packages from `requirements.txt` to the sample's dependency file.
5. Run `azd provision`, then `azd ai agent run`, and ask one question in the window that opens.
6. Run `azd deploy`, then `azd ai agent invoke "<test prompt>"`.

## Test prompts

| Ask or do | Expected |
| --- | --- |
| The pattern page's first test prompt, sent with `azd ai agent invoke` | The same result as on the laptop |

## Failure test

Set `PATTERN` to a wrong name and run it locally. It must stop at once with a clear error.

## Done when

- [ ] The deployed agent answers.
- [ ] Its steps appear in one trace.

**If a team is stuck:** If it works locally but not in Foundry, the agent's own identity is missing a role on Storage or Search.

## Good to know

- A workflow needs `ResponsesWorkflowHostServer`. `ResponsesHostServer` accepts only single agents. `host.py` chooses for you.
- P05, P07 and P16 pause for a person in the middle of a run. Run them in the app or a terminal unless you register their saved types (see `af-hosting`).
- The hosting packages are release candidates.

## Sources

- [Deploy your first hosted agent](https://learn.microsoft.com/en-us/azure/foundry/agents/quickstarts/quickstart-hosted-agent) (`agt-hosted-quickstart`)
- [Host Agent Framework in Foundry](https://learn.microsoft.com/en-us/agent-framework/hosting/foundry-hosted-agent) (`af-hosting`)
- [Hosted agents](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/hosted-agents) (`agt-hosted-concept`)
- [Deploy a hosted agent](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/deploy-hosted-agent) (`agt-hosted-deploy`)
- [Foundry hosted agent samples (Agent Framework, Python)](https://github.com/microsoft-foundry/foundry-samples/tree/main/samples/python/hosted-agents/agent-framework) (`gh-hosted-samples`)
- [Create hosted agents in VS Code](https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/vs-code-agents-workflow-pro-code) (`agt-vscode`)
- [Use a workflow as an agent](https://learn.microsoft.com/en-us/agent-framework/workflows/as-agents) (`af-as-agents`)
- [Microsoft Foundry Skill for coding agents](https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/use-microsoft-foundry-skill) (`agt-foundry-skill`)
- [Microsoft Foundry Skill (azure-skills repository)](https://github.com/microsoft/azure-skills/blob/main/skills/microsoft-foundry/SKILL.md) (`gh-foundry-skill`)
