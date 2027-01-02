# B4 Pin the version that people use

New agent versions are served at once unless you pin one. Pin before you change anything.

## Use it when

- Always, as soon as an agent passes its tests.

**Simpler option:** There is no simpler option.

## Resources and roles

- **Resources:** None.
- **Roles:** You: Foundry User.

## Build in the portal

1. Open the agent and expand **Publish**.
2. Open the version selector and choose the tested version instead of the latest one.
3. Change one word in the instructions and save. Ask the app the same question. The old version must still answer.

## Build in code

Starter: [`l4_release.py`](../../assets/starters/l4_release.py)

1. Run `python l4_release.py status <agent>`. It shows the active and the newest version.
2. In the app, either call the agent's own endpoint, which follows the pin, or send `version` in `agent_reference` with every call.

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Save a new version, then ask the app | The pinned version answers |

## Failure test

Call the project endpoint with only the agent's name. The newest version answers, even though another one is pinned.

## Done when

- [ ] The app is not affected by a new save.
- [ ] The team knows how to go back.

**If a team is stuck:** If the pin seems to do nothing, the app calls the project endpoint without a version.

## Good to know

- Only one version can be active. Foundry does not split traffic between versions.

## Sources

- [Agent versions, endpoint and routing](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/configure-agent) (`agt-configure`)
- [Agents, conversations and responses](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/runtime-components) (`agt-runtime`)
