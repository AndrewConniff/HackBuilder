# M1 Conversation memory

The service keeps the turns of one conversation. Your app keeps only its ID.

## Use it when

- Follow-up questions must work.
- People come back to the same chat.

**Simpler option:** Send single questions without a conversation when no follow-up is needed.

## Resources and roles

- **Resources:** None beyond the agent.
- **Roles:** App identity: Foundry Agent Consumer or Foundry User.

## Build in the portal

1. In the playground, ask a question and then a follow-up such as "who owns it?".
2. Open **Traces**, select the conversation ID and look at the stored turns.

## Build in code

Starter: [`m1_conversation.py`](../../assets/starters/m1_conversation.py)

1. Run `python m1_conversation.py`. Ask two related questions, and note the conversation ID.
2. Run it again with that ID. The agent still knows the first question.
3. In the app, store the conversation ID with the signed-in user, and check the owner on every call.

## Test prompts

| Ask or do | Expected |
| --- | --- |
| What happened on REC-1042? Then: who owns it? | The second answer is about REC-1042 |
| The same follow-up in a new conversation | The agent asks which record |

## Failure test

Open another user's conversation ID. The app must refuse, because the service does not know your users.

## Done when

- [ ] Follow-ups work.
- [ ] One user cannot open another user's conversation.

**If a team is stuck:** If follow-ups fail, the app creates a new conversation for every message.

## Good to know

- With basic setup, conversations are deleted after 60 days. Keep your own copy if you need them longer.

## Sources

- [Agents, conversations and responses](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/runtime-components) (`agt-runtime`)
- [Sessions](https://learn.microsoft.com/en-us/agent-framework/concepts/agents/conversations/session) (`af-session`)
- [Basic and standard agent setup](https://learn.microsoft.com/en-us/azure/foundry/agents/environment-setup) (`fnd-env-setup`)
