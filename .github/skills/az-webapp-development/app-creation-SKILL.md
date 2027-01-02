---
name: app-creation
description: >
  Companion guidance for building deployable Microsoft Foundry applications
  with an orchestrator-agent chatbot, supporting Azure resources, and a
  theme-aware Fluent user interface. Load this file for Foundry application
  builds in addition to the main az-webapp-development skill.
---

# Foundry Application Creation

## Integration

This companion reference is loaded explicitly by the scenario orchestrator and the
Generate Webapp prompt for Foundry application scenarios. The general
`.github/skills/az-webapp-development/SKILL.md` rules continue to control the
.NET application structure, data access, and Azure Developer CLI wiring.

Runtime Foundry orchestrator/specialist agents in this reference are optional
business-solution components when required by the story, not Copilot implementation
subagents. Do not create a fixed specialist roster or invoke another coding agent.
The scenario orchestrator implements and validates the chosen design directly.

Preserve imported fictional companies, people and their provenance across the app,
grounding and fixtures. Follow the [identity rules](../az-consolidated/SKILL.md)
for additional identities not supplied in the intake. Never invent real people.

## Purpose

The requirements' industry and business context govern the business experience.
When `businessUnits` are supplied, preserve their labels and the exclusive Generic meaning.
Unspecified units require no selection. Tailor personas,
pages, agent instructions, knowledge documents, tools, seed records and evaluation
cases to that scope, including explicit cross-unit handoffs when applicable.
Catalog adaptations reuse architecture only as read-only guidance: adapt the
target app to the supplied data, refresh evidence and validate independently. Never
inherit source deployment state, secrets, scopes, approvals, packages or runtime success.

Implement the confirmed Foundry agentic business workflow directly.
Use the [pattern contract](../az-scenario-requirements/references/agentic-patterns.md)
to choose a bounded single-agent baseline or justified multi-agent coordination.
Implement the smallest complete, reproducible reference that provisions the approved Azure
resources, creates the Microsoft Foundry resource and project, deploys the model, configures the
required runtime roles, and connects the business application to the real entry agent/workflow.
The [proof-of-concept delivery procedure](./SKILL.md#proof-of-concept-delivery) controls app scope,
target selection, package verification, implementation order and local evidence.
Apply the [reusable support and creation contract](
../hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract):
reuse Storage JSON/CSV, the authenticated viewer, workspace monitoring and identity/RBAC foundation;
Key Vault only for genuine secrets, plain outputs/app settings for non-secrets.
Creation is assessed from source/wiring without local scenario-test gates; build once on the authorized cloud
path or reuse a reviewed unchanged image and prove the deployed workflow afterward.

The generated reference must deploy through Bicep and `azd up`, with `azd provision`
and `azd deploy` available for their respective phases. Do not stop after creating generic Azure
infrastructure. A successful output must include Foundry-specific
infrastructure, configuration outputs, and application settings needed by the
web app.

## Non-negotiable outcome

The repository must produce a working end-to-end application with this flow:

```text
User
  -> Web app chatbot UI
  -> Chat endpoint / API route
  -> Microsoft Foundry project endpoint
  -> Entry agent / selected workflow
  -> Optional selected specialists / scoped tools
  -> Azure data/resources
```

If the Foundry resource, project, model deployment, entry agent, agent IDs or project endpoint
cannot be generated automatically, record the blocker and the actual manual steps. Explicit
placeholders may keep local work buildable, but do not constitute a complete reference or live success.
Do not silently omit Foundry or fabricate runtime responses.

## Required repository output

Use the scenario workspace, existing artifact templates and the application skill's starting layout.
Preserve the existing structure and generate only files needed for the approved design, safe setup,
validation and demonstration. Place scenario-specific agent definitions and initialization code in
the existing source/scripts structure as needed; record where their responsibilities are implemented.

## Required Azure resources

Before selecting resource types, SDKs, APIs, or model deployments, read
`.github/instructions/az-foundry.instructions.md`, research current Microsoft
Learn guidance, and consume `00-region-availability.json`.

Use the approved deployment target, Foundry resource and direct child project, model, app host,
managed identities and necessary scoped RBAC. Add storage, search, monitoring, Key Vault or other
services only when the design requires them and the central resource policy permits them.
Do not add a service merely because it appears in an example. Apply the architecture's required
networking, secrets, monitoring and data isolation without weakening controls.

For greenfield scenarios, the Foundry project is a direct child of the
`Microsoft.CognitiveServices/accounts` Foundry resource. Do not create Azure AI
Hub, hub-based projects, `aiHub`, `hubResourceId`, hub modules, or
`Microsoft.MachineLearningServices/workspaces`.

## Foundry-specific requirements

Do not treat Foundry as an afterthought. The solution must explicitly create or configure:

- `aiFoundryName`
- `aiProjectName`
- `aiProjectEndpoint`
- `modelDeploymentName`
- `orchestratorAgentId`
- any specialist agent IDs
- any search, storage, or tool connections required by those agents
- web app application settings for Foundry connectivity

Expected app settings or environment variables:

```text
AZURE_AI_PROJECT_ENDPOINT=<Foundry project endpoint>
AZURE_AI_AGENT_ID=<orchestrator agent id>
AZURE_TENANT_ID=<tenant id>
AZURE_CLIENT_ID=<managed identity client id when needed>
AZURE_MODEL_DEPLOYMENT_NAME=<model deployment name>
APPLICATIONINSIGHTS_CONNECTION_STRING=<app insights connection string>
```

Do not put secrets in repo files. If a value is secret, store it in Key Vault
and reference it from the hosting platform.

## Bicep behavior

When generating Bicep:

1. Use modules instead of one large template.
2. Parameterize names, location, SKU, model deployment name, and environment name.
3. Output all values needed by the web app and post-deployment scripts.
4. Use managed identity and RBAC instead of connection strings where supported.
5. Include diagnostic settings or observability wiring where practical.
6. Include validation comments if a resource type, API version, or property requires verification.
7. Do not invent unsupported resource properties. If uncertain, inspect the
  current Azure resource schema before generating final Bicep.
8. If using a Bicep MCP server, use it for schema lookup, diagnostics,
  formatting, best practices, and AVM discovery. Do not assume it deploys
  resources by itself.
9. Use the region and exact model deployment proven by
  `00-region-availability.json`; do not substitute static defaults.

## Deployment behavior

Follow the workflow's selected account, authorization and deployment sequence. Do not sign in,
change shared defaults or deploy as part of local application preparation. Document the required
setup steps in order, and make scenario-owned initialization safely repeatable.

## Agent creation behavior

Create agent definitions as files under `src/agents/`. Each agent file must include:

- agent name
- purpose
- system instructions
- model deployment name
- tools required
- knowledge or retrieval source required
- expected output format
- safety and fallback behavior

The orchestrator agent must:

1. Receive all web app chatbot requests.
2. Follow the confirmed pattern's routing, sequencing, aggregation or handoff contract when applicable.
3. Invoke only selected, authorized runtime agents and tools.
4. Never call a tool or agent that is not described in the generated repo.
5. Return a concise final answer to the web app.
6. Include trace-friendly metadata in logs, but not in the user-facing response unless requested.

When needed, specialist agents are narrow and task-specific. A bounded single-agent tool loop remains valid.
Do not add specialists solely to fill this example structure.

## Web app requirements

Build a small web app that:

1. Presents a chatbot interface.
2. Sends user messages to a backend API route.
3. Authenticates to Azure using DefaultAzureCredential or managed identity.
4. Calls the Foundry project endpoint and orchestrator agent.
5. Displays assistant responses.
6. Handles errors cleanly when the project endpoint, agent ID, or model deployment is missing.
7. Logs request IDs and error details to Application Insights or the selected telemetry service.

The web app must not contain hardcoded subscription IDs, tenant IDs, secrets, keys, or personal demo credentials.

## Visual design requirements

1. Derive the visual theme from the user's original scenario prompt and carry
  it through the requirements, application shell, terminology, imagery, and
  sample data. Do not replace a supplied theme with a generic Azure palette.
2. Use Fluent 2 design principles and tokens for color, type, spacing,
  elevation, focus states, and responsive behavior. Keep the result
  professional and suitable for repeated demo use.
3. Use Microsoft Fluent System Icons for primary and secondary navigation,
  common actions, status, and the chatbot. Keep icon assets local to the app
  when practical, include their required license attribution, and provide an
  accessible text label or `aria-label` for icon-only controls.
4. Use a responsive Fluent navigation shell with a clear current-page state.
  Navigation must remain keyboard accessible and usable on narrow screens.
5. Apply scenario-derived colors through semantic CSS custom properties. Meet
  WCAG 2.2 AA contrast and never rely on color alone to convey status.
6. Keep the chatbot as the primary Foundry interaction. Domain dashboards and
  data views should support that workflow rather than compete with it.
7. Validate the finished interface at desktop and mobile widths, including
  navigation, empty, loading, error, and missing-configuration states.

## MCP behavior

If MCP is used, classify the MCP layer correctly:

### Bicep MCP server

Use for:

- Bicep schema lookup
- Bicep diagnostics
- formatting
- best practices
- module discovery
- ARM-to-Bicep decompilation when needed

Do not rely on the Bicep MCP server to perform the Azure deployment. Use `azd`,
Azure CLI, GitHub Actions, or another explicit deployment mechanism.

### Foundry MCP server

Use for Foundry-related authoring or management tasks when available to the
agent or development environment. If the Foundry MCP server requires an
existing Foundry project or specific permissions, state that prerequisite
clearly.

### Custom deployment MCP server

If the current agent has a custom MCP server that can deploy Azure resources, it may expose deployment tools such as:

- `generate_bicep`
- `validate_bicep`
- `deploy_bicep`
- `create_foundry_project`
- `create_model_deployment`
- `create_agent`
- `configure_agent_tool`
- `configure_web_app_settings`
- `validate_solution`

Every tool call must be idempotent or must check for existing resources before attempting creation.

## Validation requirements

After each component's producer and authorized deployment, record real acceptance evidence that checks:

1. Foundry resource exists.
2. Foundry project exists.
3. Model deployment exists and is usable.
4. Orchestrator agent exists.
5. Every specialist required by the chosen pattern exists and can be invoked.
6. Web app exists and has required app settings.
7. Web app can reach the backend API.
8. Backend can authenticate to Azure.
9. Backend can call the Foundry project endpoint.
10. Backend can invoke the orchestrator agent.
11. Application Insights or equivalent telemetry is configured.
12. No secrets are written to files.
13. Foundry resource has a direct child project and no hub resource exists.
14. Region, model version, deployment type, SKU, quota, and capacity match the
  regional evidence.
15. The selected business workflow and a coordination-specific failure pass with correlated runtime evidence,
  including human decisions and action receipts when required. See the
  [pattern acceptance guidance](../az-scenario-requirements/references/agentic-patterns.md).

Record these results in the scenario's deployment summary or existing validation artifact.
Mark unrun checks as pending; local doubles do not prove live behavior. For example:

```markdown
# Deployment Validation

| Check | Status | Evidence | Fix if failed |
|---|---|---|---|
| Foundry resource exists | Pass/Fail | resource id or command output | remediation |
```

## Security and governance requirements

Follow these rules:

1. Use least-privilege RBAC.
2. Use managed identity where possible.
3. Store secrets in Key Vault.
4. Do not commit `.env`, `.azure`, tokens, keys, or generated credentials.
5. Include `.gitignore` entries for local environment files.
6. Avoid public endpoints for internal deployments unless the user explicitly asks for public access.
7. If using private endpoints, document required DNS and networking assumptions.
8. Include teardown guidance that avoids deleting shared resources unless explicitly marked as created by this repo.

## README requirements

The README must include:

1. What the solution deploys.
2. The confirmed generated architecture and runtime diagrams.
3. Prerequisites.
4. Deployment steps.
5. Configuration values produced by deployment.
6. How the web app connects to Foundry.
7. How the selected agentic pattern produces the industry/business-unit result.
8. How MCP is used, if used.
9. Validation steps.
10. Troubleshooting.
11. Teardown steps.

Embed the generated architecture/runtime diagrams for the confirmed pattern.
Show actual ownership, typed handoffs, tools/data, human gates and failure paths.
Do not invent a three-specialist roster or imply every solution needs one.

## Failure handling

If Foundry resources were omitted, stop and fix the infrastructure. Do not proceed as if the deployment is complete.

If Foundry resource creation is blocked by permissions, region availability,
API version, model availability, quota, or preview limitations:

1. Document the blocker.
2. Provide the failed command or validation evidence.
3. Create the closest valid Bicep or script placeholder.
4. Add exact remediation steps to `docs/troubleshooting.md`.
5. Keep the web app settings as placeholders and ensure the app fails with a readable error.

## Acceptance criteria

The output is acceptable only when one of these is true:

### Fully automated success

- `azd up` provisions Azure infrastructure.
- Foundry resource and project are created.
- Model deployment exists.
- Agents are created or configured.
- Web app is deployed.
- Web app can chat with the orchestrator agent.

### Documented partial automation

This records incomplete preparation, not successful runtime acceptance or a review-ready scenario.
Finish the manual steps and prove the chosen agentic behavior before claiming completion.

- Azure infrastructure is deployed.
- Foundry cannot be fully automated due to a verified limitation.
- The repo includes scripts, placeholders, validation checks, and clear manual steps.
- The web app contains app settings for the Foundry endpoint and agent ID.
- The README explains exactly how to complete the missing Foundry configuration.

Do not produce a repository that deploys only generic resources and leaves Foundry undefined.
