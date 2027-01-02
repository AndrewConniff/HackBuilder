# Known Azure resource issues

Generated from `../assets/known-issues.json` by `python scripts\known_issues.py --write-doc`.
Edit the register, not this file.

## ai-search

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| blocker | bicep | The keyless agent search tool needs Search Index Data Contributor and Search Service Contributor for the Foundry identity, plus a project connection. | Declare both role assignments and the connection. | [link](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/ai-search) |
| blocker | bicep | Roles-only access needs disableLocalAuth true; setting authOptions (aadOrApiKey) requires keys to stay enabled. | Set disableLocalAuth true and do not declare authOptions. | [link](https://learn.microsoft.com/azure/search/search-security-enable-roles) |
| blocker | bicep | Keyless indexer or vectorizer calls to a model need a Search identity with Cognitive Services OpenAI User on the Foundry account. | Enable the Search system identity and assign that role. | [link](https://learn.microsoft.com/azure/search/search-how-to-managed-identities) |
| rework | deployment | Search role assignments can take 5 to 10 minutes to apply. | Retry index setup with backoff after assigning roles. | [link](https://learn.microsoft.com/azure/search/search-security-enable-roles) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |
| note | bicep | The service name is permanent and must be globally unique. | Derive the name from a uniqueString token. | [link](https://learn.microsoft.com/azure/search/search-create-service-portal) |
| note | bicep | Semantic ranker defaults to the free plan and returns billing errors once the monthly allowance is used. | Set semanticSearch to standard only when the hack needs more than the free allowance. | [link](https://learn.microsoft.com/azure/search/semantic-how-to-enable-disable) |

## api-management

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| blocker | architecture | Consumption cannot host MCP servers; Developer takes 30 to 40 minutes to create. | Use BasicV2 for MCP. | [link](https://learn.microsoft.com/azure/api-management/mcp-server-overview) |
| rework | deployment | A deleted API Management name is held for 48 hours unless purged. | Purge on teardown or use a new name. | [link](https://learn.microsoft.com/azure/api-management/soft-delete) |
| rework | architecture | BasicV2 cannot reach network-isolated backends, and Consumption has no Log Analytics request logs. | Keep backends publicly reachable with identity auth, and log requests to Application Insights. | [link](https://learn.microsoft.com/azure/api-management/api-management-features) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |

## app-service

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| blocker | bicep | azd container deploy needs an existing container-ready Linux site with registry identity and app settings. | Provision the DOCKER placeholder, identity pull and settings in Bicep before azd deploy. | [link](https://learn.microsoft.com/azure/developer/azure-developer-cli/app-service-containers) |
| blocker | architecture | Deployment slots need Standard or higher. | Do not design slot swaps on B1. | [link](https://learn.microsoft.com/azure/app-service/deploy-staging-slots) |
| rework | architecture | F1 and D1 have no Always On, and Linux free-tier apps using managed identity can run out of memory. | Default web apps to B1. | [link](https://github.com/microsoft/vscode-azureresourcegroups/blob/main/resources/agents/azure-deploy/prepare/references/sku-matrix.md) |
| rework | architecture | FTP, local Git and build-service deploys need basic authentication. | Deploy with Entra authentication (azd or zip deploy). | [link](https://learn.microsoft.com/azure/app-service/deploy-authentication-types) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |

## automation

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| rework | deployment | A webhook URL is a secret and is returned only on first deployment. | Store it in Key Vault during first deployment, or avoid webhooks. | [link](https://learn.microsoft.com/azure/automation/automation-webhooks) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |
| note | architecture | Enabling the account identity overrides VM identities used by hybrid jobs. | Grant the account identity the roles the runbooks need. | [link](https://learn.microsoft.com/azure/automation/enable-managed-identity-for-automation) |

## bing-grounding

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| rework | bicep | Grounding with Bing uses location global and an API-key connection, not managed identity. | Set location global and store the connection key as the one keyless exception. | [link](https://github.com/microsoft-foundry/foundry-samples/blob/595ac2c4a6d7d7fa7edf8aeb4af3267cc838cc16/infrastructure/infrastructure-setup-bicep/45-basic-agent-bing/modules/add-bing-search-tool.bicep) |
| rework | architecture | Bing grounding sends data outside the Azure compliance boundary under separate terms. | Use it only when the scenario accepts that data handling. | [link](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/bing-tools) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |

## bot-service

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| blocker | bicep | New multi-tenant bots are not supported, and the resource needs an app ID and tenant. | Use SingleTenant or UserAssignedMSI and set msaAppId, msaAppTenantId and, for MSI, msaAppMSIResourceId. | [link](https://learn.microsoft.com/azure/bot-service/bot-service-manage-settings?view=azure-bot-service-4.0) |
| blocker | bicep | Azure Bot is not offered in most regions. | Set the bot location to global, not the hack region. | [link](https://learn.microsoft.com/azure/bot-service/provision-azure-bot?view=azure-bot-service-4.0) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |

## communication-email

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| blocker | bicep | Email cannot be sent until the domain is linked to the Communication Services resource and the sender identity has a role. | Link the Azure-managed domain and assign the app identity a role on the resource. | [link](https://learn.microsoft.com/azure/communication-services/concepts/email/email-domain-and-sender-authentication) |
| blocker | bicep | Communication resources are global and need a dataLocation. | Set location global and dataLocation explicitly. | [link](https://learn.microsoft.com/azure/templates/microsoft.communication/2023-04-01/communicationservices) |
| rework | architecture | SMTP sending needs an Entra application client secret. | Send with the email SDK and managed identity instead of SMTP. | [link](https://learn.microsoft.com/azure/communication-services/quickstarts/email/send-email-smtp/smtp-authentication) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |
| note | architecture | Communication Services Email retires on September 30, 2028. | Do not make it a long-term dependency. | [link](https://learn.microsoft.com/azure/communication-services/acs-retirement-and-breaking-changes-guide) |

## container-apps

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| blocker | bicep | A system identity does not exist until the app does, so the first private image pull fails. | Use a user-assigned identity with AcrPull granted before the app, and keep ARM-audience tokens enabled on the registry. | [link](https://learn.microsoft.com/azure/container-apps/managed-identity-image-pull) |
| blocker | deployment | A postprovision hook that rolls out the app with az deployment group create breaks the reference deployment method, and an approval-guarded infra change is then needed to fix it. | Store the image values with azd env set, bind them in main.parameters.json, run a second azd provision with a guard variable so the hook does not rerun. Only the portable Skillable export may redeploy its ARM template directly. | observed: FBC-Deployment-Lessons.md |
| rework | bicep | azd needs an azd-service-name tag matching azure.yaml, and a later provision can overwrite the deployed image. | Tag the app and preserve the current image with the SERVICE_{NAME}_RESOURCE_EXISTS pattern. | [link](https://learn.microsoft.com/azure/developer/azure-developer-cli/container-apps-workflows) |
| rework | deployment | azd required Docker to be running even during foundation provisioning. | Start Docker before azd provision, or configure remote build. | observed: FBC-Deployment-Lessons.md |
| rework | bicep | Calling a dynamic session pool needs the Azure ContainerApps Session Executor role. | Assign that role on the pool to the calling identity. | [link](https://learn.microsoft.com/azure/container-apps/sessions-usage) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |
| note | architecture | Container Apps builders exist only in preview API versions. | Build images with the container registry instead unless preview is accepted. | [link](https://learn.microsoft.com/azure/templates/microsoft.app/2024-10-02-preview/builders/builds) |
| note | deployment | An environment can take up to 10 minutes to create. | Allow the time before treating it as failed. | [link](https://learn.microsoft.com/azure/container-apps/workload-profiles-manage-cli) |
| note | bicep | What-if reports deletes when security defaults such as enableFips or networkRuleBypassAllowedForTasks are omitted on update. | Declare those supported security defaults explicitly. | observed: FBC-Deployment-Lessons.md |

## container-registry

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| blocker | deployment | az acr build fails in its dependency scan on FROM --platform=$BUILDPLATFORM ('unable to understand line'). | Use plain FROM lines. ACR Tasks builds on linux/amd64, so the image is the same. | [link](https://github.com/Azure/acr/issues/697) |
| blocker | architecture | Private endpoints need the Premium registry tier, which is not allowed. | Design registry access over the public endpoint with managed identity. | [link](https://learn.microsoft.com/azure/container-registry/container-registry-skus) |
| rework | bicep | An ABAC-enabled registry ignores AcrPull and gives tasks no default source access. | Keep RBAC-only permissions mode and use AcrPull. | [link](https://learn.microsoft.com/azure/container-registry/container-registry-rbac-abac-repository-permissions) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |

## cosmos-db

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| blocker | architecture | Entra-authenticated SDK calls cannot create or delete databases and containers. | Create every database and container in Bicep, never from app code. | [link](https://learn.microsoft.com/azure/cosmos-db/troubleshoot-forbidden) |
| blocker | bicep | Cosmos data access uses its own SQL role assignments, not Azure RBAC roles. | Declare a sqlRoleAssignments resource for each identity that reads or writes data. | [link](https://learn.microsoft.com/azure/cosmos-db/reference-data-plane-security) |
| rework | architecture | The partition key cannot be changed, and moving serverless to provisioned is one-way and can exceed the 4000 RU/s cap. | Decide partition key and capacity mode before the first deployment. | [link](https://learn.microsoft.com/azure/cosmos-db/change-partition-key) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |
| note | bicep | Account names are globally unique, 3 to 44 lowercase letters, numbers and hyphens. | Build the name from a prefix and uniqueString. | [link](https://learn.microsoft.com/azure/azure-resource-manager/management/resource-name-rules) |

## event-grid

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| blocker | bicep | Managed-identity delivery needs the topic identity to hold the destination's sender role. | Enable the topic identity, assign the role, then create the subscription with identity delivery. | [link](https://learn.microsoft.com/azure/event-grid/deliver-events-using-managed-identity) |
| blocker | architecture | A partner topic is created by the partner, and only after a partner configuration authorizes it. | Deploy the authorization, then treat the partner topic and its subscriptions as a later step, not starter Bicep. | [link](https://learn.microsoft.com/azure/event-grid/partner-events-overview) |
| blocker | bicep | Each source allows one system topic, and subscribing directly on a source creates one implicitly. | Declare the system topic first and attach every subscription to it. | [link](https://learn.microsoft.com/azure/event-grid/system-topics) |
| rework | architecture | Custom and system topics push events; namespace topics are a different Standard-tier model. | Pick the model from the delivery pattern before writing Bicep. | [link](https://learn.microsoft.com/azure/event-grid/choose-right-tier) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |
| note | bicep | With local authentication off, publishers cannot use keys or SAS. | Set disableLocalAuth true and grant publishers an Event Grid data role. | [link](https://learn.microsoft.com/azure/event-grid/authenticate-with-microsoft-entra-id) |

## foundry

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| blocker | bicep | Agent file upload returns 403 ResourceMsiTokenDoesntHavePermissionsOnStorage when the project identity can only read one container: Foundry writes uploaded files to the connected storage account with that identity, and waiting does not clear it. | Grant the project identity Storage Blob Data Contributor at storage-account scope with a role-assignment condition that excludes coach-only and held-back containers. | [link](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/file-search) |
| blocker | bicep | Creating a project fails unless the parent account has a managed identity, allowProjectManagement and a custom subdomain. | Set identity, allowProjectManagement true and customSubDomainName on the AIServices account, and give the project an identity. | [link](https://learn.microsoft.com/azure/foundry/how-to/create-projects) |
| blocker | bicep | Re-deploying a Foundry account without publicNetworkAccess is rejected: 'PublicNetworkAccess is required for this resource'. The first deployment can succeed and a later rollout of the same template then fail. | Declare publicNetworkAccess explicitly on the account (Enabled when the design uses a public Entra-only endpoint). | observed: FBC-Deployment-Lessons.md |
| blocker | bicep | Parallel writes to one Foundry account (projects, model deployments) fail with a conflict. | Chain the account's project and deployments with dependsOn: account, then each model, then the project. | [link](https://github.com/Azure/azure-dev/issues/9398) |
| blocker | bicep | Keyless use needs the Foundry User role (formerly Azure AI User) for both the person and the project identity. | Assign Foundry User to the user and the project managed identity at the required scope. | [link](https://learn.microsoft.com/azure/foundry/concepts/rbac-foundry) |
| rework | architecture | Basic agent setup needs no capability host; only one is allowed per scope and changing it means delete and recreate. | Omit capability hosts for basic setup. | [link](https://learn.microsoft.com/azure/foundry/agents/concepts/capability-hosts) |
| rework | architecture | Turning completion content filters partly or fully off needs Microsoft approval. | Keep the default filter unless an approved custom policy already exists. | [link](https://learn.microsoft.com/azure/ai-foundry/openai/how-to/content-filters) |
| rework | architecture | Agent tools vary by model, and Microsoft's tool support table can lag behind the newest pinned model. | Check the table for the model in default-model.json; if a needed tool is missing or unlisted, prove it with a test deployment. | [link](https://learn.microsoft.com/azure/foundry/agents/concepts/limits-quotas-regions) |
| rework | deployment | A deleted Foundry account name is held for 48 hours unless purged. | Purge on teardown, or generate a new unique name for redeployment. | [link](https://learn.microsoft.com/azure/ai-services/recover-purge-resources) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |
| note | deployment | What-if on an existing account can predict deleting the undeclared armFeatures legal-acceptance flags. | Record the delta and warn; verify the account and project after deployment instead of blocking. | observed: .github/skills/hack-builder-workflow/SKILL.md |
| note | architecture | Models retire; the model picker skips any with less than 180 days left, and text-embedding-3-small retires 2028-02-09. | Keep the pinned model for an existing hack; rebuild the starter to pick a newer one. | [link](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule) |

## functions

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| blocker | bicep | Flex needs its deployment blob container and identity configuration when the app is created. | Create the container first, set functionAppConfig.deployment.storage and assign Storage Blob Data Contributor. | [link](https://learn.microsoft.com/azure/azure-functions/functions-infrastructure-as-code) |
| blocker | bicep | Keyless AzureWebJobsStorage needs identity settings and Storage Blob Data Owner plus binding roles. | Set the AzureWebJobsStorage identity settings and assign the roles. | [link](https://learn.microsoft.com/azure/azure-functions/manage-connections) |
| blocker | architecture | A Flex Consumption plan hosts one function app. | Declare one FC1 plan per function app. | [link](https://learn.microsoft.com/azure/azure-functions/flex-consumption-plan) |
| rework | bicep | Flex rejects or ignores FUNCTIONS_WORKER_RUNTIME, FUNCTIONS_EXTENSION_VERSION and WEBSITE_RUN_FROM_PACKAGE. | Configure the runtime under functionAppConfig and omit those settings. | [link](https://learn.microsoft.com/azure/azure-functions/functions-app-settings) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |

## general

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |

## key-vault

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| blocker | deployment | A soft-deleted vault or secret blocks reuse of its name during retention. | Purge on teardown, recover, or use a new name. | [link](https://learn.microsoft.com/azure/key-vault/general/key-vault-recovery) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |
| rework | bicep | Soft-delete retention can only be set when the vault is created. | Set softDeleteRetentionInDays 7 on first creation. | [link](https://learn.microsoft.com/azure/key-vault/general/soft-delete-overview) |
| note | bicep | Vault names are globally unique, 3 to 24 characters. | Truncate the generated name to 24 characters. | [link](https://learn.microsoft.com/azure/azure-resource-manager/management/resource-name-rules) |

## logic-apps

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| blocker | architecture | Standard Logic Apps cannot run with storage shared-key access disabled, and the scenario allows only one storage account. | Use a Consumption workflow, or report the conflict with keyless storage before choosing Standard. | [link](https://learn.microsoft.com/azure/logic-apps/create-single-tenant-workflows-azure-portal) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |
| rework | bicep | Only some connectors support managed identity, and managed API connections need an access policy for the principal. | Confirm each connector supports identity and declare the V2 connection with its access policy. | [link](https://learn.microsoft.com/azure/logic-apps/authenticate-with-managed-identity) |
| rework | architecture | Custom connector resources serve Consumption workflows; Standard workflows use built-in connector extensions. | Declare customApis only for Consumption logic apps. | [link](https://learn.microsoft.com/azure/logic-apps/custom-connector-overview) |

## managed-identity

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| blocker | bicep | Parallel federated credential writes on one identity fail with 409, and each identity allows at most 20. | Chain credentials with dependsOn and match issuer, subject and audience exactly. | [link](https://learn.microsoft.com/entra/workload-id/workload-identity-federation-considerations) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |

## monitor

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |
| rework | deployment | A log alert fails to deploy when its table does not exist yet. | Create alerts only on tables that already receive data. | [link](https://learn.microsoft.com/azure/azure-monitor/alerts/alerts-troubleshoot-log) |
| rework | bicep | Metric and activity log alert rules use location global, not the workload region. | Set location to global. | [link](https://learn.microsoft.com/azure/azure-monitor/alerts/resource-manager-alerts-metric) |
| rework | bicep | Entra ingestion needs Monitoring Metrics Publisher, and browser telemetry cannot use Entra at all. | Keep the connection string in app settings and local auth enabled; the shared starter does this. | [link](https://learn.microsoft.com/azure/azure-monitor/app/azure-ad-authentication) |
| rework | deployment | A deleted Log Analytics workspace name is held for 14 days. | Recover it, force delete on teardown, or use a new name. | [link](https://learn.microsoft.com/azure/azure-monitor/logs/delete-workspace) |
| note | deployment | Settings survive resource deletion, and logAnalyticsDestinationType can read back null after a successful write. | Delete settings on teardown, keep Dedicated in Bicep and treat a null readback as pending. | observed: FBC-Deployment-Lessons.md |
| note | deployment | Application Insights creates default smart detection rules and alerts on its own. | Expect them in the inventory; do not delete them. | [link](https://learn.microsoft.com/azure/azure-monitor/alerts/proactive-arm-config) |
| note | bicep | Workbook samples name the resource with a GUID and keep the title in displayName. | Name workbooks with guid() and set displayName. | [link](https://learn.microsoft.com/azure/templates/microsoft.insights/workbooks) |

## playwright

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |
| rework | bicep | The Playwright Workspace Reader role cannot run tests. | Assign a workspace role that permits test runs. | [link](https://learn.microsoft.com/azure/app-testing/playwright-workspaces/how-to-manage-workspace-access) |

## rbac

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |
| rework | bicep | Changing an assignment's GUID name, or reusing it for a recreated identity, fails. | Use guid(scope, principalId, roleId) and keep it stable. | [link](https://learn.microsoft.com/azure/azure-resource-manager/bicep/scenarios-rbac) |
| rework | bicep | Without principalType, assignments to new identities fail intermittently. | Set principalType ServicePrincipal and use the principal object ID. | [link](https://learn.microsoft.com/azure/azure-resource-manager/bicep/scenarios-rbac) |

## service-bus

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| blocker | architecture | Service Bus Basic has no topics or subscriptions. | Use Standard when the design publishes to topics. | [link](https://learn.microsoft.com/azure/service-bus-messaging/service-bus-quickstart-topics-subscriptions-portal) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |
| rework | bicep | Sessions, partitioning and duplicate detection are fixed at creation, forwarding targets must exist first, and parallel writes to one entity conflict. | Set those properties on creation and order dependent entities with dependsOn. | [link](https://learn.microsoft.com/azure/service-bus-messaging/service-bus-resource-manager-exceptions) |
| rework | architecture | With local authentication off, SAS rules produce no usable tokens. | Set disableLocalAuth true and assign Service Bus data roles. | [link](https://learn.microsoft.com/azure/service-bus-messaging/disable-local-authentication) |

## signalr

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| blocker | bicep | Keyless SignalR needs a data role that matches the service mode. | Assign SignalR App Server (Default mode) or SignalR Service Owner (Serverless), then set disableLocalAuth true. | [link](https://learn.microsoft.com/azure/azure-signalr/signalr-concept-authorize-azure-active-directory) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |

## static-web-apps

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |
| rework | architecture | Static Web Apps is offered in only a few regions (not westus3), so using it blocks almost every region. | Host the web front end on Container Apps or App Service unless the scenario needs Static Web Apps. | [link](https://github.com/microsoft/azure-skills/blob/main/.github/plugins/azure-skills/skills/azure-prepare/references/services/static-web-apps/region-availability.md) |
| rework | architecture | The managed API has no managed identity, and linking your own Functions app needs Standard. | Use a separate Functions app on Standard when the API calls Azure services. | [link](https://learn.microsoft.com/azure/static-web-apps/faq) |

## storage

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| blocker | bicep | Creating an account gives the creator no data access to blobs or queues. | Assign blob and queue data roles to the app identity and the deploying user. | [link](https://learn.microsoft.com/azure/storage/queues/assign-azure-role-data-access) |
| blocker | bicep | Storage names are globally unique, 3 to 24 lowercase letters and numbers. | Build the name from a short prefix and uniqueString, without hyphens. | [link](https://learn.microsoft.com/azure/azure-resource-manager/management/resource-name-rules) |
| blocker | architecture | With shared key off, account and service SAS fail; only user delegation SAS works. | Use Entra-authenticated clients and no account or service SAS. | [link](https://learn.microsoft.com/azure/storage/common/shared-key-authorization-prevent) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |
| note | bicep | An account that permits anonymous access lets a container be made public. | Set allowBlobPublicAccess false. | [link](https://learn.microsoft.com/azure/storage/blobs/anonymous-read-access-configure) |
| note | deployment | A just-deleted container, queue or table name can conflict for a short time. | Do not delete and recreate the same child in one run. | [link](https://learn.microsoft.com/troubleshoot/azure/azure-storage/blobs/alerts/troubleshoot-storage-client-application-errors) |

## web-pubsub

| Severity | Stage | Issue | Do this | Source |
| --- | --- | --- | --- | --- |
| blocker | bicep | Issuing client tokens with Entra needs both generateToken and clientConnection write actions; roles can take 30 minutes to apply. | Assign Web PubSub Service Owner to the token issuer and retry after deployment. | [link](https://learn.microsoft.com/azure/azure-web-pubsub/howto-generate-client-access-url) |
| rework | bicep | The resource policy check rejects Bicep resource loops in compiled templates. | Declare each resource explicitly instead of using a for loop. | observed: scripts/resource_policy.py |
| rework | architecture | Disabling local auth removes the signature from upstream event requests. | Validate an Entra token on the upstream handler. | [link](https://learn.microsoft.com/azure/azure-web-pubsub/howto-disable-local-auth) |

## Regions where a resource cannot be deployed

Scanned 2026-12-31 by `python scripts\regions.py scan`. Each hack blocks the union for the
resources it uses. Anything not listed is available in every region scanned.

| Resource, feature or model | Blocked regions |
| --- | --- |
| microsoft.apimanagement/service | australiacentral2, brazilsoutheast, francesouth, germanynorth, norwaywest, southafricawest, switzerlandwest, uaecentral |
| microsoft.app/builders | australiacentral, australiacentral2, brazilsoutheast, denmarkeast, indiasouthcentral, israelcentral, norwaywest, qatarcentral, southafricawest, southeastasia3, switzerlandwest, taiwannorth, westindia |
| microsoft.app/containerapps | australiacentral, australiacentral2, brazilsoutheast, denmarkeast, indiasouthcentral, israelcentral, norwaywest, qatarcentral, southafricawest, southeastasia3, switzerlandwest, taiwannorth, westindia |
| microsoft.app/jobs | australiacentral, australiacentral2, brazilsoutheast, denmarkeast, indiasouthcentral, israelcentral, norwaywest, qatarcentral, southafricawest, southeastasia3, switzerlandwest, taiwannorth, westindia |
| microsoft.app/managedenvironments | australiacentral, australiacentral2, brazilsoutheast, denmarkeast, indiasouthcentral, israelcentral, norwaywest, qatarcentral, southafricawest, southeastasia3, switzerlandwest, taiwannorth, westindia |
| microsoft.app/sessionpools | australiacentral, australiacentral2, brazilsoutheast, denmarkeast, indiasouthcentral, israelcentral, norwaywest, qatarcentral, southafricawest, southeastasia3, switzerlandwest, taiwannorth, westindia |
| microsoft.automation/automationaccounts | austriaeast, belgiumcentral, chilecentral, denmarkeast, indiasouthcentral, indonesiacentral, newzealandnorth, southeastasia3, taiwannorth, westindia |
| microsoft.cognitiveservices/accounts | australiacentral, australiacentral2, australiasoutheast, austriaeast, belgiumcentral, brazilsoutheast, chilecentral, denmarkeast, francesouth, germanynorth, indiasouthcentral, indonesiacentral, israelcentral, koreasouth, mexicocentral, newzealandnorth, norwaywest, southafricawest, southeastasia3, taiwannorth, uaecentral, westindia |
| microsoft.containerregistry/registries | southafricawest, westindia |
| microsoft.documentdb/databaseaccounts | australiacentral2, brazilsoutheast, francesouth, germanynorth, jioindiacentral, norwaywest, southafricawest, switzerlandwest, uaecentral |
| microsoft.eventgrid/namespaces | australiacentral2, austriaeast, brazilsoutheast, denmarkeast, francesouth, germanynorth, indiasouthcentral, norwaywest, qatarcentral, southafricawest, southeastasia3, switzerlandwest, uaecentral, westindia |
| microsoft.eventgrid/partnertopics | australiacentral2, brazilsoutheast, francesouth, germanynorth, norwaywest, southafricawest, switzerlandwest, uaecentral |
| microsoft.eventgrid/systemtopics | australiacentral2, brazilsoutheast, francesouth, germanynorth, norwaywest, southafricawest, switzerlandwest, uaecentral |
| microsoft.eventgrid/topics | australiacentral2, brazilsoutheast, francesouth, germanynorth, norwaywest, southafricawest, switzerlandwest, uaecentral |
| microsoft.insights/components | southeastasia3, westcentralus, westindia |
| microsoft.insights/scheduledqueryrules | southeastasia3, westindia |
| microsoft.insights/workbooks | southeastasia3, westindia |
| microsoft.keyvault/vaults | australiacentral2, brazilsoutheast, francesouth, germanynorth, jioindiacentral, norwaywest, southafricawest, switzerlandwest, uaecentral |
| microsoft.loadtestservice/playwrightworkspaces | australiacentral, australiacentral2, australiasoutheast, austriaeast, belgiumcentral, brazilsouth, brazilsoutheast, canadacentral, canadaeast, centralindia, centralus, chilecentral, denmarkeast, eastus2, francecentral, francesouth, germanynorth, germanywestcentral, indiasouthcentral, indonesiacentral, israelcentral, italynorth, japanwest, jioindiacentral, jioindiawest, koreacentral, koreasouth, malaysiawest, mexicocentral, newzealandnorth, northcentralus, northeurope, norwayeast, norwaywest, polandcentral, qatarcentral, southafricanorth, southafricawest, southcentralus, southeastasia, southeastasia3, southindia, spaincentral, swedencentral, switzerlandwest, taiwannorth, uaecentral, uaenorth, uksouth, ukwest, westcentralus, westindia, westus, westus2 |
| microsoft.logic/workflows | australiacentral, australiacentral2, jioindiacentral, southeastasia3 |
| microsoft.managedidentity/userassignedidentities | australiacentral2, brazilsoutheast, francesouth, germanynorth, jioindiacentral, norwaywest, uaecentral |
| microsoft.operationalinsights/workspaces | southeastasia3, westindia |
| microsoft.search/searchservices | australiacentral, australiacentral2, brazilsoutheast, francesouth, norwaywest, southafricawest, uaecentral, westindia |
| microsoft.servicebus/namespaces | australiacentral2, brazilsoutheast, francesouth, germanynorth, jioindiacentral, norwaywest, southafricawest, switzerlandwest, taiwannorth, uaecentral |
| microsoft.signalrservice/signalr | australiacentral2, belgiumcentral, brazilsoutheast, chilecentral, denmarkeast, francesouth, germanynorth, indiasouthcentral, israelcentral, jioindiacentral, koreasouth, mexicocentral, norwaywest, southafricawest, southeastasia3, uaecentral, westindia |
| microsoft.signalrservice/webpubsub | australiacentral2, belgiumcentral, brazilsoutheast, chilecentral, denmarkeast, francesouth, germanynorth, indiasouthcentral, israelcentral, jioindiacentral, koreasouth, mexicocentral, norwaywest, southafricawest, southeastasia3, uaecentral, westindia |
| microsoft.storage/storageaccounts | australiacentral2, brazilsoutheast, francesouth, germanynorth, jioindiacentral, norwaywest, southafricawest, switzerlandwest, uaecentral |
| microsoft.web/connections | australiacentral, australiacentral2, jioindiacentral, southeastasia3 |
| microsoft.web/customapis | australiacentral, australiacentral2, jioindiacentral, southeastasia3 |
| microsoft.web/serverfarms | australiacentral2, brazilsoutheast, francesouth, germanynorth, jioindiacentral, norwaywest, southafricawest, southeastasia3, switzerlandwest, uaecentral |
| microsoft.web/sites | australiacentral2, brazilsoutheast, francesouth, germanynorth, jioindiacentral, norwaywest, southafricawest, southeastasia3, switzerlandwest, uaecentral |
| microsoft.web/staticsites | australiacentral, australiacentral2, australiaeast, australiasoutheast, austriaeast, belgiumcentral, brazilsouth, brazilsoutheast, canadacentral, canadaeast, centralindia, chilecentral, denmarkeast, eastus, francecentral, francesouth, germanynorth, germanywestcentral, indiasouthcentral, indonesiacentral, israelcentral, italynorth, japaneast, japanwest, jioindiacentral, jioindiawest, koreacentral, koreasouth, malaysiawest, mexicocentral, newzealandnorth, northcentralus, northeurope, norwayeast, norwaywest, polandcentral, qatarcentral, southafricanorth, southafricawest, southcentralus, southeastasia, southeastasia3, southindia, spaincentral, swedencentral, switzerlandnorth, switzerlandwest, taiwannorth, uaecentral, uaenorth, uksouth, ukwest, westcentralus, westindia, westus, westus3 |
| apim-basicv2 | australiacentral2, austriaeast, belgiumcentral, brazilsoutheast, chilecentral, indiasouthcentral, israelcentral, jioindiacentral, jioindiawest, koreasouth, mexicocentral, norwaywest, qatarcentral, southafricawest, southeastasia3, taiwannorth, westcentralus, westindia |
| flex-consumption | australiacentral, australiacentral2, brazilsoutheast, chilecentral, denmarkeast, indiasouthcentral, qatarcentral, southeastasia3, westindia |
| foundry-agents | australiacentral, australiacentral2, australiasoutheast, austriaeast, belgiumcentral, brazilsouth, brazilsoutheast, centralindia, chilecentral, denmarkeast, eastasia, francesouth, germanynorth, indiasouthcentral, indonesiacentral, israelcentral, italynorth, jioindiacentral, jioindiawest, koreasouth, malaysiawest, mexicocentral, newzealandnorth, northeurope, norwaywest, qatarcentral, southafricawest, southeastasia3, taiwannorth, uaecentral, ukwest, westindia, westus2 |
| gpt-4.1-mini/DataZoneStandard | australiacentral, australiacentral2, australiaeast, australiasoutheast, austriaeast, belgiumcentral, brazilsouth, brazilsoutheast, canadacentral, canadaeast, centralindia, chilecentral, denmarkeast, eastasia, francesouth, germanynorth, indiasouthcentral, indonesiacentral, israelcentral, japaneast, japanwest, jioindiacentral, jioindiawest, koreacentral, koreasouth, malaysiawest, mexicocentral, newzealandnorth, northeurope, norwayeast, norwaywest, qatarcentral, southafricanorth, southafricawest, southeastasia, southeastasia3, southindia, switzerlandnorth, switzerlandwest, taiwannorth, uaecentral, uaenorth, uksouth, ukwest, westcentralus, westindia, westus2 |
| gpt-4.1-mini/GlobalStandard | australiacentral, australiacentral2, australiasoutheast, austriaeast, belgiumcentral, brazilsoutheast, centralindia, chilecentral, denmarkeast, eastasia, francesouth, germanynorth, indiasouthcentral, indonesiacentral, israelcentral, japanwest, jioindiacentral, jioindiawest, koreasouth, malaysiawest, mexicocentral, newzealandnorth, northeurope, norwaywest, qatarcentral, southafricawest, southeastasia3, taiwannorth, uaecentral, ukwest, westcentralus, westindia, westus2 |
| gpt-4.1-mini/Standard | australiacentral, australiacentral2, australiasoutheast, austriaeast, belgiumcentral, brazilsouth, brazilsoutheast, canadacentral, centralindia, centralus, chilecentral, denmarkeast, eastasia, francesouth, germanynorth, germanywestcentral, indiasouthcentral, indonesiacentral, israelcentral, italynorth, japanwest, jioindiacentral, jioindiawest, koreacentral, koreasouth, malaysiawest, mexicocentral, newzealandnorth, northeurope, norwayeast, norwaywest, polandcentral, qatarcentral, southafricanorth, southafricawest, southeastasia, southeastasia3, spaincentral, switzerlandwest, taiwannorth, uaecentral, uaenorth, ukwest, westcentralus, westindia, westus2 |
| gpt-5-mini/DataZoneStandard | australiacentral, australiacentral2, australiaeast, australiasoutheast, austriaeast, belgiumcentral, brazilsouth, brazilsoutheast, canadacentral, canadaeast, centralindia, chilecentral, denmarkeast, eastasia, francesouth, germanynorth, indiasouthcentral, indonesiacentral, israelcentral, japaneast, japanwest, jioindiacentral, jioindiawest, koreacentral, koreasouth, mexicocentral, newzealandnorth, northeurope, norwayeast, norwaywest, qatarcentral, southafricanorth, southafricawest, southeastasia, southeastasia3, southindia, switzerlandnorth, switzerlandwest, taiwannorth, uaecentral, uaenorth, uksouth, ukwest, westcentralus, westindia, westus2 |
| gpt-5-mini/GlobalStandard | australiacentral, australiacentral2, australiasoutheast, austriaeast, belgiumcentral, brazilsoutheast, canadacentral, centralindia, chilecentral, denmarkeast, eastasia, francesouth, germanynorth, indiasouthcentral, indonesiacentral, israelcentral, japanwest, jioindiacentral, jioindiawest, koreasouth, mexicocentral, newzealandnorth, northeurope, norwaywest, qatarcentral, southafricawest, southeastasia3, switzerlandwest, taiwannorth, uaecentral, ukwest, westcentralus, westindia, westus2 |
| gpt-5-mini/Standard | australiacentral, australiacentral2, australiaeast, australiasoutheast, austriaeast, belgiumcentral, brazilsouth, brazilsoutheast, canadacentral, canadaeast, centralindia, centralus, chilecentral, denmarkeast, eastasia, eastus, eastus2, francecentral, francesouth, germanynorth, germanywestcentral, indiasouthcentral, indonesiacentral, israelcentral, italynorth, japaneast, japanwest, jioindiacentral, jioindiawest, koreacentral, koreasouth, malaysiawest, mexicocentral, newzealandnorth, northcentralus, northeurope, norwayeast, norwaywest, polandcentral, qatarcentral, southafricanorth, southafricawest, southcentralus, southeastasia, southeastasia3, southindia, spaincentral, swedencentral, switzerlandnorth, switzerlandwest, taiwannorth, uaecentral, uaenorth, uksouth, ukwest, westcentralus, westeurope, westindia, westus, westus2, westus3 |
| text-embedding-3-small/DataZoneStandard | australiacentral, australiacentral2, australiasoutheast, austriaeast, belgiumcentral, brazilsouth, brazilsoutheast, canadacentral, canadaeast, centralindia, chilecentral, denmarkeast, eastasia, francesouth, germanynorth, indiasouthcentral, indonesiacentral, israelcentral, japanwest, jioindiacentral, jioindiawest, koreasouth, mexicocentral, newzealandnorth, northeurope, norwayeast, norwaywest, qatarcentral, southafricanorth, southafricawest, southeastasia3, switzerlandnorth, switzerlandwest, taiwannorth, uaecentral, uaenorth, uksouth, ukwest, westcentralus, westindia, westus2 |
| text-embedding-3-small/GlobalStandard | australiacentral, australiacentral2, australiasoutheast, austriaeast, belgiumcentral, brazilsoutheast, centralindia, chilecentral, denmarkeast, eastasia, francesouth, germanynorth, indiasouthcentral, indonesiacentral, israelcentral, japanwest, jioindiacentral, jioindiawest, koreasouth, mexicocentral, newzealandnorth, norwaywest, qatarcentral, southafricawest, southeastasia3, taiwannorth, uaecentral, ukwest, westcentralus, westindia, westus2 |
| text-embedding-3-small/Standard | australiacentral, australiacentral2, australiasoutheast, austriaeast, belgiumcentral, brazilsouth, brazilsoutheast, canadacentral, centralindia, centralus, chilecentral, denmarkeast, eastasia, francecentral, francesouth, germanynorth, germanywestcentral, indiasouthcentral, indonesiacentral, israelcentral, italynorth, japanwest, jioindiacentral, jioindiawest, koreacentral, koreasouth, malaysiawest, mexicocentral, newzealandnorth, northcentralus, northeurope, norwayeast, norwaywest, polandcentral, qatarcentral, southafricanorth, southafricawest, southcentralus, southeastasia, southeastasia3, southindia, spaincentral, swedencentral, switzerlandwest, taiwannorth, uaecentral, uksouth, ukwest, westcentralus, westeurope, westindia, westus2, westus3 |
