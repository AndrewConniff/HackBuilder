targetScope = 'resourceGroup'

// Agent-only hacks: a ready Foundry project with its models, data, tracing and access. No app hosting.

@description('Destination environment name; azd supplies it, delivery uses the resource group name.')
@minLength(1)
@maxLength(64)
param environmentName string = toLower(resourceGroup().name)

@description('Object ID of the signed-in deploying user.')
@minLength(1)
param deployerPrincipalId string = deployer().objectId

@description('Scenario project name beneath the Foundry account.')
@minLength(2)
@maxLength(64)
param projectName string = 'agents'

@description('Add a basic AI Search service and connection only when the scenario retrieves over an index.')
param includeSearch bool = false

@description('basic by default; standard (S1) only past 15 indexes or 5 GB of vectors in one service.')
@allowed(['basic', 'standard'])
param searchSku string = 'basic'

@description('Pattern access switches: agentPublisher, projectModelAccess, searchModelAccess, foundrySearchAccess, traceAccess.')
param patternAccess string[] = []

@description('Private agent-state container for work that agents share or must do only once (P15, P14).')
param includeAgentState bool = false

@description('P14: Event Grid topic and a Flex Consumption Function. Coach and reference only; learner exports refuse it.')
param includeEventFunction bool = false

@description('Second run only: start the agent from Blob events, after the function code is deployed.')
param createEventSubscription bool = false

@description('Name of the agent the Function calls. Coach and reference only.')
param foundryAgentName string = ''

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

var roles = {
  foundryUser: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '53ca6127-db72-4b80-b1b0-d745d6d5456d')
  blobReader: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1')
  blobContributor: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'ba92f5b4-2d11-453d-a403-e96b0029c9fe')
  searchReader: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '1407120a-92aa-4202-b7e9-c0e197c71c8f')
  searchContributor: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '8ebe5a00-799e-43f5-93ac-243d3dce84a7')
  logReader: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '73c42c96-874c-492b-b04d-ab87d138a893')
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
  }
}

// Foundry's tracing connection accepts only the connection string, so local ingestion stays enabled here.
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

module foundryProject 'foundry-project.bicep' = {
  name: 'foundry-project'
  params: {
    foundryName: foundry.name
    projectName: projectName
    location: location
    environmentName: environmentName
    storageName: storage.name
    insightsName: insights.name
    deployerPrincipalId: deployerPrincipalId
    includeSearch: includeSearch
    searchSku: searchSku
  }
  dependsOn: [
    dataContainer
  ]
}

module patterns 'modules/patterns.bicep' = {
  name: 'patterns'
  params: {
    location: location
    suffix: suffix
    foundryName: foundry.name
    foundryPrincipalId: foundry.identity.principalId
    projectName: projectName
    createProject: true
    projectPrincipalId: foundryProject.outputs.projectPrincipalId
    projectEndpoint: foundryProject.outputs.projectEndpoint
    storageName: storage.name
    insightsName: insights.name
    deployerPrincipalId: deployerPrincipalId
    runnerPrincipalId: deployerPrincipalId
    runnerPrincipalType: 'User'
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
resource userFoundry 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(foundry.id, deployerPrincipalId, roles.foundryUser)
  scope: foundry
  properties: {
    principalId: deployerPrincipalId
    principalType: 'User'
    roleDefinitionId: roles.foundryUser
  }
}

resource userData 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(storage.id, deployerPrincipalId, roles.blobContributor)
  scope: storage
  properties: {
    principalId: deployerPrincipalId
    principalType: 'User'
    roleDefinitionId: roles.blobContributor
  }
}

resource userLogs 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(workspace.id, deployerPrincipalId, roles.logReader)
  scope: workspace
  properties: {
    principalId: deployerPrincipalId
    principalType: 'User'
    roleDefinitionId: roles.logReader
  }
}

@description('Actual project endpoint from the provider.')
output APP_FOUNDRY_PROJECT_ENDPOINT string = foundryProject.outputs.projectEndpoint

@description('Project resource ID for agent initialization and access checks.')
output AZURE_FOUNDRY_PROJECT_ID string = foundryProject.outputs.projectId

@description('Chat model deployment name for agents.')
output AZURE_FOUNDRY_MODEL_DEPLOYMENT_NAME string = foundryProject.outputs.chatDeploymentName

@description('Embedding model deployment name for retrieval and memory.')
output AZURE_FOUNDRY_EMBEDDING_DEPLOYMENT_NAME string = foundryProject.outputs.embeddingDeploymentName

@description('Storage account that holds the participant data container.')
output AZURE_STORAGE_ACCOUNT_NAME string = storage.name

@description('Private participant data container for agent grounding.')
output APP_DATA_CONTAINER_URI string = '${storage.properties.primaryEndpoints.blob}${dataContainer.name}'

@description('Search endpoint when included, otherwise empty.')
output AZURE_SEARCH_ENDPOINT string = includeSearch ? 'https://srch-${suffix}.search.windows.net' : ''

@description('Container for shared agent state; empty unless a pattern needs it.')
output AZURE_AGENT_STATE_CONTAINER string = patterns.outputs.AZURE_AGENT_STATE_CONTAINER

@description('Function app for the event-driven pattern; empty unless P14 is used.')
output AZURE_FUNCTION_APP_NAME string = patterns.outputs.AZURE_FUNCTION_APP_NAME

@description('Client ID for GitHub workflows; empty unless E5 or L4 is used. Not a secret.')
output AZURE_GITHUB_CLIENT_ID string = patterns.outputs.AZURE_GITHUB_CLIENT_ID