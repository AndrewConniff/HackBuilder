# Foundry invocation adapter

The [.NET business app][app] now includes and connects the [canonical client source][source].
This small standalone project links that same file for adapter tests and repository-local project references.
For independent reuse outside the app, copy that file and the required Azure.Identity reference;
do not copy this project's relative source link without adapting it.
It invokes a real, existing named agent through the cloud Foundry Responses API. It does not create agents,
choose models, grant roles, deploy resources or return mock success.

## Integration

Use the reviewed project endpoint and agent name from deployment initialization, never hard-coded reference targets.
The existing app already depends on Azure.Identity. In Azure, construct the client with its workload identity:

```csharp
var credential = new ManagedIdentityCredential(
    ManagedIdentityId.FromUserAssignedClientId(configuredManagedIdentityClientId));
var client = new FoundryAgentClient(httpClient, credential, configuredProjectEndpoint, configuredAgentName);
var answer = await client.AskAsync(userInput, cancellationToken);
```

Import `Azure.Identity` and `Fbc.Templates.Foundry`. Inject/reuse a managed HttpClient with a finite timeout
appropriate to the scenario, and disable automatic redirects on its handler.
Use AzureCliCredential only for an explicitly selected operator-development path; that is not runtime MI proof.
Provision the policy-permitted project access separately. Surface errors in the app's normal notification/logging
path without logging tokens, prompts, response bodies or private tool traces.
Render answers as text, not untrusted HTML. Add a plain-language explanation/tooltip for the agent action.

This is deliberately single-turn and synchronous from the user's perspective. The named agent's service-selected
version is used; capture its installed version during initialization and review updates.
Do not add shared conversation/response IDs across users. Stateful chat, streaming, client-executed function calls,
background polling and scenario-specific grounding/tool acceptance need an explicit integration beyond this component.
Incomplete, refused, malformed, empty and HTTP-error responses are not passing answers.

## Evidence and checks

Public API evidence reviewed December 29, 2026: [Foundry runtime components][api], especially the REST
agent-reference example. It specifies `{projectEndpoint}/openai/v1/responses`, the `https://ai.azure.com/`
token audience and `agent_reference: {name, type: "agent_reference"}`. This is cloud Foundry, not Foundry Local.
No extra preview SDK is needed for this small HTTP path.

```powershell
dotnet test "reusable templates\foundry-invocation\tests\Fbc.FoundryInvocation.Tests.csproj"
```

HTTP doubles verify request shape, token scope, assistant-text extraction and explicit failures.
They do not prove model/agent availability, grounding, tool execution, project permissions or deployed managed identity.
Run those checks in the authorized Azure scenario, from the actual application path.
Build/test dependencies are .NET 10 and the declared NuGet packages on the selected build host.
They are not new workstation requirements for an explicitly remote-built app.
Follow the [resource policy][policy] and [portable dependency contract][dependencies].

[app]: ../dotnet-hack-app/README.md
[source]: ../dotnet-hack-app/src/FbcHackApp.Web/Services/FoundryAgentClient.cs
[api]: https://learn.microsoft.com/azure/foundry/agents/concepts/runtime-components#generate-a-response-with-an-agent
[policy]: ../../.github/skills/hack-builder-workflow/references/allowed-azure-resources.md
[dependencies]: ../../PREREQUISITES.md#portable-per-scenario-deployment-contract
