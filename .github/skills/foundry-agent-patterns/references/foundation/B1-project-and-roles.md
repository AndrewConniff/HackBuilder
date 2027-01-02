# B1 Project, model and roles

One Foundry project, one model and the right roles, before any pattern.

## Use it when

- Every scenario.

**Simpler option:** There is no simpler option.

## Resources and roles

- **Resources:** One Foundry resource and project (basic setup), one chat model, Application Insights.
- **Roles:** Creator: Foundry Account Owner or Foundry Owner. Team members: Foundry User. Project identity: Foundry User on the Foundry resource.

## Build in the portal

1. Open ai.azure.com with the **New Foundry** switch on. Select the project name, then **Create new project**. Under **Advanced options**, choose the scenario's resource group and region.
2. Select **Build** > **Catalog** > **Model Catalog**, find the scenario's model and select **Deploy** > **Default settings**. Note the deployment name.
3. Copy the project endpoint from the project's welcome page.
4. Select **Manage** > **Project details** > **Users** > **Add user** for each team member.
5. Do T1 now, so that the first test is already traced.

## Build in code

1. The scenario's own deployment files create these resources. Use the portal steps to check them.
2. Set `FOUNDRY_PROJECT_ENDPOINT` and `FOUNDRY_MODEL`, then run `az login`.

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Ask the model one question in the playground | An answer |

## Failure test

Sign in as a person without a role. Access must be refused.

## Done when

- [ ] The model answers.
- [ ] Each team member can open the project.
- [ ] Traces are connected.

**If a team is stuck:** Roles can take up to 10 minutes to work. The roles were renamed: Foundry User was Azure AI User.

## Good to know

- Basic setup is the default. Standard setup is only for cases where the data must stay in your own resources.

## Sources

- [Set up Foundry resources: project, model and access](https://learn.microsoft.com/en-us/azure/foundry/tutorials/quickstart-create-foundry-resources) (`fnd-setup`)
- [Create a Foundry project](https://learn.microsoft.com/en-us/azure/foundry/how-to/create-projects) (`fnd-create-project`)
- [Role-based access control for Foundry](https://learn.microsoft.com/en-us/azure/foundry/concepts/rbac-foundry) (`fnd-rbac`)
- [Deploy a model in the Foundry portal](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/how-to/deploy-foundry-models) (`fnd-deploy-model`)
- [Foundry feature availability by region](https://learn.microsoft.com/en-us/azure/foundry/reference/region-support) (`fnd-regions`)
- [Basic and standard agent setup](https://learn.microsoft.com/en-us/azure/foundry/agents/environment-setup) (`fnd-env-setup`)
- [What is Foundry Agent Service](https://learn.microsoft.com/en-us/azure/foundry/agents/overview) (`agt-overview`)
- [Foundry SDKs and endpoints](https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/sdk-overview) (`fnd-sdk`)
- [What's new in the Foundry docs](https://learn.microsoft.com/en-us/azure/foundry/whats-new-foundry) (`fnd-whats-new`)
- [AI Skills Navigator (replaces Azure Skills Navigator)](https://aiskillsnavigator.microsoft.com/) (`web-skills-navigator`)
