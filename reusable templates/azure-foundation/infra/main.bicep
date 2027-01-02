targetScope = 'resourceGroup'

@description('Destination environment name; azd supplies it, delivery uses the resource group name.')
@minLength(1)
@maxLength(64)
param environmentName string = toLower(resourceGroup().name)

@description('Object ID of the signed-in deploying user.')
@minLength(1)
param deployerPrincipalId string = deployer().objectId

@description('Names of genuinely required external secrets. Empty means no Key Vault; never list Azure service keys.')
param requiredSecretNames string[] = []

@description('Add a Storage Queue on the same account only when the scenario has events.')
param includeQueue bool = false

@description('Basic by default; Standard when many learners push large images.')
@allowed(['Basic', 'Standard'])
param registrySku string = 'Basic'

@description('Create the Foundry project, models and connections. Off when learners create them.')
param includeProject bool = true

@description('Project name beneath the Foundry account.')
@minLength(2)
@maxLength(64)
param projectName string = 'hack'

@description('Add a basic AI Search service and connection only when the scenario retrieves over an index.')
param includeSearch bool = false

@allowed(['basic', 'standard'])
param searchSku string = 'basic'

@description('Published app image digest without sha256:. Empty on the first run; the deploy hook supplies it.')
param imageDigest string = ''

@description('Repository of the published app image in this registry.')
param imageRepository string = 'hack-app'

@description('Business-facing display name shown by the app.')
param displayName string = ''

@description('Named agent created by the deploy hook; empty until then.')
param foundryAgentName string = ''

@description('Pattern access switches: agentPublisher, projectModelAccess, searchModelAccess, foundrySearchAccess, traceAccess.')
param patternAccess string[] = []

@description('Private agent-state container for work that agents share or must do only once (P15, P14).')
param includeAgentState bool = false

@description('P14: Event Grid topic and a Flex Consumption Function. Coach and reference only; learner exports refuse it.')
param includeEventFunction bool = false

@description('Second run only: start the agent from Blob events, after the function code is deployed.')
param createEventSubscription bool = false

@description('Pinned version of the agent the Function calls.')
param agentVersion string = ''

@description('E5 and L4: a GitHub sign-in identity with no stored secret.')
param includeGithubIdentity bool = false

@description('owner/name of the repository that may sign in. Required with includeGithubIdentity.')
param githubRepository string = ''

param githubBranch string = 'main'

@description('L4: the GitHub identity may also read Application Insights.')
param githubMonitoringAccess bool = false

@description('Azure region to deploy to. Regions listed in blocked-regions.json are refused.')
@metadata({ azd: { type: 'location' } })
param region string

@description('Regions where at least one resource or model in this hack is not available.')
var blockedRegions = loadJsonContent('blocked-regions.json')
var location = contains(blockedRegions, toLower(region)) ? fail('This hack cannot be deployed to ${region}. Blocked regions: ${join(blockedRegions, ', ')}') : toLower(region)

@description('One stable suffix for resources in the destination group.')
var suffix = uniqueString(resourceGroup().id)

@description('Reference-only tags. The export helper removes only SecurityControl for portable delivery.')
var tags = {
  SecurityControl: 'Ignore'
  'azd-env-name': environmentName
}

@description('Storage Blob Data Contributor for scenario data and app state.')
var blobContributor = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'ba92f5b4-2d11-453d-a403-e96b0029c9fe')

@description('Storage Blob Data Reader for participant-visible scenario fixtures.')
var blobReader = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1')

@description('AcrPull for the application identity.')
var acrPull = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '7f951dda-4ed3-4680-a7ca-43fe172d538d')

@description('AcrPush for the deploying user; this does not grant image deletion.')
var acrPush = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '8311e382-0749-4cb8-b61a-304f252e45ec')

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' = {
  name: 'id-app-${suffix}'
  location: location
  tags: tags
}

resource storage 'Microsoft.Storage/storageAccounts@2025-06-01' = {
  name: 'st${suffix}'
  location: location
  tags: tags
  kind: 'StorageV2'
  identity: {
    type: 'SystemAssigned'
  }
  sku: {
    name: 'Standard_LRS'
  }
  properties: {
    accessTier: 'Hot'
    supportsHttpsTrafficOnly: true
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
    allowSharedKeyAccess: false
    defaultToOAuthAuthentication: true
  }
}

resource blobs 'Microsoft.Storage/storageAccounts/blobServices@2025-06-01' = {
  parent: storage
  name: 'default'
}

resource dataContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' = {
  parent: blobs
  name: 'scenario-data'
  properties: {
    publicAccess: 'None'
  }
}

resource queues 'Microsoft.Storage/storageAccounts/queueServices@2025-06-01' = if (includeQueue) {
  parent: storage
  name: 'default'
}

resource eventQueue 'Microsoft.Storage/storageAccounts/queueServices/queues@2025-06-01' = if (includeQueue) {
  parent: queues
  name: 'scenario-events'
}

// Storage Queue Data Reader lets the viewer peek without removing messages.
resource appQueue 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (includeQueue) {
  name: guid('scenario-events', identity.id, '19e7f393-937e-4f77-808e-94535e297925')
  scope: eventQueue
  properties: {
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '19e7f393-937e-4f77-808e-94535e297925')
  }
}

resource accountsContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' = {
  parent: blobs
  name: 'app-accounts'
  properties: {
    publicAccess: 'None'
  }
}

resource keysContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' = {
  parent: blobs
  name: 'app-session-keys'
  properties: {
    publicAccess: 'None'
  }
}

resource registry 'Microsoft.ContainerRegistry/registries@2025-11-01' = {
  name: 'acr${suffix}'
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  sku: {
    name: registrySku
  }
  properties: {
    adminUserEnabled: false
    anonymousPullEnabled: false
    roleAssignmentMode: 'LegacyRegistryPermissions'
  }
}

resource workspace 'Microsoft.OperationalInsights/workspaces@2025-07-01' = {
  name: 'log-${suffix}'
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
    workspaceCapping: {
      dailyQuotaGb: 1
    }
    features: {
      disableLocalAuth: true
    }
  }
}

// The connection string in app settings is enough for telemetry, so no extra publisher role is needed.
resource insights 'Microsoft.Insights/components@2020-02-02' = {
  name: 'appi-${suffix}'
  location: location
  tags: tags
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: workspace.id
    RetentionInDays: 30
  }
}

resource appEnvironment 'Microsoft.App/managedEnvironments@2025-07-01' = {
  name: 'cae-${suffix}'
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    appLogsConfiguration: {
      destination: 'azure-monitor'
    }
    workloadProfiles: [
      {
        name: 'Consumption'
        workloadProfileType: 'Consumption'
      }
    ]
  }
}

resource platformLogs 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'container-apps-workspace'
  scope: appEnvironment
  properties: {
    workspaceId: resourceId('Microsoft.OperationalInsights/workspaces', workspace.name)
    logAnalyticsDestinationType: 'Dedicated'
    logs: [
      {
        category: 'ContainerAppConsoleLogs'
        enabled: true
      }
      {
        category: 'ContainerAppSystemLogs'
        enabled: true
      }
    ]
  }
}

resource foundry 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
  name: 'ai-${suffix}'
  location: location
  tags: tags
  kind: 'AIServices'
  sku: {
    name: 'S0'
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    customSubDomainName: 'ai-${suffix}'
    allowProjectManagement: true
    disableLocalAuth: true
    publicNetworkAccess: 'Enabled'
  }
}

resource vault 'Microsoft.KeyVault/vaults@2025-05-01' = if (!empty(requiredSecretNames)) {
  name: 'kv-${suffix}'
  location: location
  tags: tags
  properties: {
    tenantId: tenant().tenantId
    sku: {
      family: 'A'
      name: 'standard'
    }
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 7
    enablePurgeProtection: false
    enabledForDeployment: false
    enabledForDiskEncryption: false
    enabledForTemplateDeployment: false
  }
}

resource userLogs 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(workspace.id, deployerPrincipalId, '73c42c96-874c-492b-b04d-ab87d138a893')
  scope: workspace
  properties: {
    principalId: deployerPrincipalId
    principalType: 'User'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '73c42c96-874c-492b-b04d-ab87d138a893')
  }
}

resource userIdentity 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(identity.id, deployerPrincipalId, 'f1a07417-d97a-45cb-824c-7a7467783830')
  scope: identity
  properties: {
    principalId: deployerPrincipalId
    principalType: 'User'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'f1a07417-d97a-45cb-824c-7a7467783830')
  }
}

resource userFoundry 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(foundry.id, deployerPrincipalId, '53ca6127-db72-4b80-b1b0-d745d6d5456d')
  scope: foundry
  properties: {
    principalId: deployerPrincipalId
    principalType: 'User'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '53ca6127-db72-4b80-b1b0-d745d6d5456d')
  }
}

resource appSecrets 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(requiredSecretNames)) {
  name: guid(vault.id, identity.id, '4633458b-17de-408a-b874-0445c86b69e6')
  scope: vault
  properties: {
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '4633458b-17de-408a-b874-0445c86b69e6')
  }
}

resource userSecrets 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(requiredSecretNames)) {
  name: guid(vault.id, deployerPrincipalId, 'b86a8fe4-44ce-4948-aee5-eccb2c155cd7')
  scope: vault
  properties: {
    principalId: deployerPrincipalId
    principalType: 'User'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'b86a8fe4-44ce-4948-aee5-eccb2c155cd7')
  }
}

resource appData 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(dataContainer.id, identity.id, blobReader)
  scope: dataContainer
  properties: {
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: blobReader
  }
}

resource appAccounts 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(accountsContainer.id, identity.id, blobContributor)
  scope: accountsContainer
  properties: {
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: blobContributor
  }
}

resource appKeys 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(keysContainer.id, identity.id, blobContributor)
  scope: keysContainer
  properties: {
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: blobContributor
  }
}

resource userStorage 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(storage.id, deployerPrincipalId, blobContributor)
  scope: storage
  properties: {
    principalId: deployerPrincipalId
    principalType: 'User'
    roleDefinitionId: blobContributor
  }
}

resource appRegistry 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(registry.id, identity.id, acrPull)
  scope: registry
  properties: {
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: acrPull
  }
}

resource userRegistry 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(registry.id, deployerPrincipalId, acrPush)
  scope: registry
  properties: {
    principalId: deployerPrincipalId
    principalType: 'User'
    roleDefinitionId: acrPush
  }
}

// The models always deploy; the project, connections and access only when the hack provides the project.
module foundryProject 'foundry-project.bicep' = {
  name: 'foundry-project'
  params: {
    createProject: includeProject
    foundryName: foundry.name
    projectName: projectName
    location: location
    environmentName: environmentName
    storageName: storage.name
    insightsName: insights.name
    deployerPrincipalId: deployerPrincipalId
    appPrincipalId: identity.properties.principalId
    includeSearch: includeSearch
    searchSku: searchSku
  }
  dependsOn: [
    dataContainer
  ]
}

// The app is added by the deploy hook once its image exists; the first run skips it.
module patterns 'modules/patterns.bicep' = {
  name: 'patterns'
  params: {
    location: location
    suffix: suffix
    foundryName: foundry.name
    foundryPrincipalId: foundry.identity.principalId
    projectName: projectName
    createProject: includeProject
    projectPrincipalId: foundryProject.outputs.projectPrincipalId
    projectEndpoint: foundryProject.outputs.projectEndpoint
    storageName: storage.name
    insightsName: insights.name
    deployerPrincipalId: deployerPrincipalId
    runnerPrincipalId: identity.properties.principalId
    runnerPrincipalType: 'ServicePrincipal'
    includeSearch: includeSearch
    searchName: foundryProject.outputs.searchName
    searchPrincipalId: foundryProject.outputs.searchPrincipalId
    patternAccess: patternAccess
    includeAgentState: includeAgentState
    includeEventFunction: includeEventFunction
    createEventSubscription: createEventSubscription
    agentName: foundryAgentName
    agentVersion: agentVersion
    includeGithubIdentity: includeGithubIdentity
    githubRepository: githubRepository
    githubBranch: githubBranch
    githubMonitoringAccess: githubMonitoringAccess
    environmentName: environmentName
  }
}

// The app is added by the deploy hook once its image exists; the first run skips it.
module viewer 'viewer.bicep' = if (!empty(imageDigest)) {
  name: 'viewer'
  params: {
    environmentName: environmentName
    region: region
    imageRepository: imageRepository
    imageDigest: imageDigest
    displayName: displayName
    includeQueue: includeQueue
    foundryProjectEndpoint: includeProject && !empty(foundryAgentName) ? foundryProject.outputs.projectEndpoint : ''
    foundryAgentName: includeProject ? foundryAgentName : ''
  }
  dependsOn: [
    appData
    appAccounts
    appKeys
    appRegistry
    platformLogs
  ]
}

@description('Foundry project endpoint; empty when learners create the project.')
output APP_FOUNDRY_PROJECT_ENDPOINT string = foundryProject.outputs.projectEndpoint

@description('Chat model deployment name for agents; present even when learners create the project.')
output AZURE_FOUNDRY_MODEL_DEPLOYMENT_NAME string = foundryProject.outputs.chatDeploymentName

@description('App URL once the viewer is deployed.')
output APP_PUBLIC_URL string = !empty(imageDigest) ? viewer!.outputs.APP_PUBLIC_URL : ''

@description('Managed identity resource ID to attach to the chosen app host.')
output AZURE_MANAGED_IDENTITY_ID string = identity.id

@description('Client ID for the app ManagedIdentityCredential and Blob clients.')
output AZURE_CLIENT_ID string = identity.properties.clientId

@description('Private-container Blob service endpoint, accessed with managed identity.')
output AZURE_STORAGE_BLOB_ENDPOINT string = storage.properties.primaryEndpoints.blob

@description('Storage account name for scoped deployment-user initialization.')
output AZURE_STORAGE_ACCOUNT_NAME string = storage.name

@description('Registry name used by the existing reviewed remote-build helper.')
output AZURE_CONTAINER_REGISTRY_NAME string = registry.name

@description('Actual registry login endpoint, not the registry name.')
output AZURE_CONTAINER_REGISTRY_ENDPOINT string = registry.properties.loginServer

@description('Actual managed environment resource ID; deploy the viewer only after its image and data exist.')
output AZURE_CONTAINER_APPS_ENVIRONMENT_ID string = appEnvironment.id

@description('Workspace resource ID for monitoring verification.')
output AZURE_LOG_ANALYTICS_WORKSPACE_ID string = workspace.id

@description('Workspace customer ID for authorized log queries; not a shared key.')
output AZURE_LOG_ANALYTICS_WORKSPACE_CUSTOMER_ID string = workspace.properties.customerId

@description('Application Insights resource ID for scoped telemetry verification.')
output APPLICATIONINSIGHTS_RESOURCE_ID string = insights.id

@description('Telemetry connection string used by app settings.')
output APPLICATIONINSIGHTS_CONNECTION_STRING string = insights.properties.ConnectionString

@description('Account-state blob consumed by the existing authenticated viewer and initializer.')
output APP_ACCOUNTS_BLOB_URI string = '${storage.properties.primaryEndpoints.blob}${accountsContainer.name}/accounts.json'

@description('Session-protection blob consumed by the existing authenticated viewer.')
output APP_SESSION_KEYS_BLOB_URI string = '${storage.properties.primaryEndpoints.blob}${keysContainer.name}/keys.xml'

@description('Participant data container; the viewer shows every JSON, CSV, Excel and text blob in it.')
output APP_DATA_CONTAINER_URI string = '${storage.properties.primaryEndpoints.blob}${dataContainer.name}'

@description('Optional scenario event queue the viewer peeks, or empty.')
output APP_QUEUE_URI string = includeQueue ? '${storage.properties.primaryEndpoints.queue}scenario-events' : ''

@description('Foundry parent account resource ID; learner projects are intentionally not completed here.')
output AZURE_FOUNDRY_ACCOUNT_ID string = foundry.id

@description('Foundry parent account name for the optional coach stage or learner project creation.')
output AZURE_FOUNDRY_ACCOUNT_NAME string = foundry.name

@description('Actual Foundry parent managed identity principal ID.')
output AZURE_FOUNDRY_ACCOUNT_PRINCIPAL_ID string = foundry.identity.principalId

@description('Actual vault URI only when genuine secrets were requested; no secret values are outputs.')
output AZURE_KEY_VAULT_URI string = !empty(requiredSecretNames) ? vault!.properties.vaultUri : ''

@description('Container for shared agent state; empty unless a pattern needs it.')
output AZURE_AGENT_STATE_CONTAINER string = patterns.outputs.AZURE_AGENT_STATE_CONTAINER

@description('Function app for the event-driven pattern; empty unless P14 is used.')
output AZURE_FUNCTION_APP_NAME string = patterns.outputs.AZURE_FUNCTION_APP_NAME

@description('Client ID for GitHub workflows; empty unless E5 or L4 is used. Not a secret.')
output AZURE_GITHUB_CLIENT_ID string = patterns.outputs.AZURE_GITHUB_CLIENT_ID
