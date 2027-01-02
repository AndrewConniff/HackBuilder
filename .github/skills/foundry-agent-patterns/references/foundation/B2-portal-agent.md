# B2 Build an agent in the portal

One prompt agent with a name, a model and instructions. Every role in every pattern starts here.

## Use it when

- The low-code path for each role.

**Simpler option:** There is no simpler option.

## Resources and roles

- **Resources:** The project from B1.
- **Roles:** You: Foundry User.

## Build in the portal

1. Select **Build** > **Agents** > **Create agent** and enter the role's name exactly as the pattern page shows it.
2. Keep **Text**. Clear **Use the Microsoft Copilot harness**, because memory, the portal optimizer and project-level calls do not support it. The choice cannot be changed later.
3. Select the model and paste the instructions. Replace every `<placeholder>`.
4. Select **Save**. Each save creates a new version.
5. Ask the test prompts from the pattern page, then open **Traces**.

## Build in code

Starter: [`p01_single_agent.py`](../../assets/starters/p01_single_agent.py)

1. Use `p01_single_agent.py`. It creates the same kind of agent and prints its version.
2. To use portal agents in a multi-agent starter, set `AGENT_SOURCE=portal` and `AGENT_VERSIONS={"extract": "3", "write": "2"}`.

## Test prompts

| Ask or do | Expected |
| --- | --- |
| The pattern page's first test prompt | The expected answer |

## Failure test

Leave one placeholder in the instructions and ask who the agent works for. Then fix it.

## Done when

- [ ] The name matches the starter.
- [ ] No placeholder is left.
- [ ] The tested version number is written down.

**If a team is stuck:** An agent that ignores new instructions is usually being tested in an old chat. Start a new one.

## Good to know

- Foundry's visual workflow designer was retired on 1 December 2026. Connect portal agents with the starters instead.
- Without the harness, put a skill's text into the instructions, or add it through a toolbox (see `tool-skills`).

## Sources

- [Create and test an agent in the Foundry portal](https://learn.microsoft.com/en-us/azure/foundry/quickstarts/get-started-code) (`agt-portal-quickstart`)
- [Create a prompt agent](https://learn.microsoft.com/en-us/azure/foundry/agents/quickstarts/prompt-agent) (`agt-prompt-quickstart`)
- [Microsoft Copilot harness for prompt agents (preview)](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/use-tools-skills-copilot-harness) (`agt-harness`)
- [Use skills with Foundry agents](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/skills) (`tool-skills`)
- [Foundry visual workflows (retired) and migration guide](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/workflow) (`agt-visual-workflow`)
- [Toolbox overview](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/toolbox-overview) (`tool-toolbox`)
- [Build a toolbox and use it with a hosted agent](https://learn.microsoft.com/en-us/azure/foundry/agents/quickstarts/quickstart-toolbox-agent) (`tool-toolbox-quickstart`)
