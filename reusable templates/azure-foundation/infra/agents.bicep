targetScope = 'resourceGroup'

// Agent-only hacks: a ready Foundry project with its models, data, tracing and access. No app hosting.

@description('The destination azd environment name, not a source scenario name.')
@minLength(1)
@maxLength(64)
param environmentName string

@description('Object ID of the signed-in deploying user, resolved by azd.')
@minLength(1)
param deployerPrincipalId string

@description('Scenario project name beneath the Foundry account.')
@minLength(2)
@maxLength(64)
param projectName string = 'agents'

@description('Add a basic AI Search service and connection only when the scenario retrieves over an index.')
param includeSearch bool = false

@description('basic by default; standard (S1) only past 15 indexes or 5 GB of vectors in one service.')
@allowed(['basic', 'standard'])
param searchSku string = 'basic'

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
  }
}

resource chatModel 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: foundry
  name: 'gpt-5-mini'
  tags: tags
  sku: {
    name: 'GlobalStandard'
    capacity: 10
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: 'gpt-5-mini'
      version: '2025-08-07'
    }
    versionUpgradeOption: 'NoAutoUpgrade'
  }
}

// Writes to one Foundry parent are serialized to avoid conflicts.
resource embeddingModel 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: foundry
  name: 'text-embedding-3-small'
  tags: tags
  sku: {
    name: 'GlobalStandard'
    capacity: 10
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: 'text-embedding-3-small'
      version: '1'
    }
  }
  dependsOn: [
    chatModel
  ]
}

resource project 'Microsoft.CognitiveServices/accounts/projects@2025-06-01' = {
  parent: foundry
  name: projectName
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    displayName: projectName
  }
  dependsOn: [
    embeddingModel
  ]
}

resource tracing 'Microsoft.CognitiveServices/accounts/projects/connections@2025-06-01' = {
  parent: project
  name: 'app-insights'
  properties: {
    category: 'AppInsights'
    target: insights.id
    authType: 'ApiKey'
    credentials: {
      key: insights.properties.ConnectionString
    }
    metadata: {
      ApiType: 'Azure'
      ResourceId: insights.id
    }
  }
}

resource dataConnection 'Microsoft.CognitiveServices/accounts/projects/connections@2025-06-01' = {
  parent: project
  name: 'scenario-data'
  properties: {
    category: 'AzureStorageAccount'
    target: storage.properties.primaryEndpoints.blob
    authType: 'AAD'
    metadata: {
      ApiType: 'Azure'
      ResourceId: storage.id
      location: location
    }
  }
}

resource search 'Microsoft.Search/searchServices@2025-05-01' = if (includeSearch) {
  name: 'srch-${suffix}'
  location: location
  tags: tags
  sku: {
    name: searchSku
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    replicaCount: 1
    partitionCount: 1
    disableLocalAuth: true
  }
}

resource searchConnection 'Microsoft.CognitiveServices/accounts/projects/connections@2025-06-01' = if (includeSearch) {
  parent: project
  name: 'ai-search'
  properties: {
    category: 'CognitiveSearch'
    target: 'https://srch-${suffix}.search.windows.net'
    authType: 'AAD'
    metadata: {
      ApiType: 'Azure'
      ResourceId: search.id
      location: location
    }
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

resource projectData 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(dataContainer.id, project.id, roles.blobReader)
  scope: dataContainer
  properties: {
    principalId: project.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.blobReader
  }
}

resource projectSearch 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (includeSearch) {
  name: guid('srch-${suffix}', project.id, roles.searchReader)
  scope: search
  properties: {
    principalId: project.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.searchReader
  }
}

resource userSearch 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (includeSearch) {
  name: guid('srch-${suffix}', deployerPrincipalId, roles.searchContributor)
  scope: search
  properties: {
    principalId: deployerPrincipalId
    principalType: 'User'
    roleDefinitionId: roles.searchContributor
  }
}

resource searchData 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (includeSearch) {
  name: guid(dataContainer.id, 'srch-${suffix}', roles.blobReader)
  scope: dataContainer
  properties: {
    principalId: search!.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.blobReader
  }
}

@description('Actual project endpoint from the provider.')
output APP_FOUNDRY_PROJECT_ENDPOINT string = project.properties.endpoints['AI Foundry API']

@description('Project resource ID for agent initialization and access checks.')
output AZURE_FOUNDRY_PROJECT_ID string = project.id

@description('Chat model deployment name for agents.')
output AZURE_FOUNDRY_MODEL_DEPLOYMENT_NAME string = chatModel.name

@description('Embedding model deployment name for retrieval and memory.')
output AZURE_FOUNDRY_EMBEDDING_DEPLOYMENT_NAME string = embeddingModel.name

@description('Storage account that holds the participant data container.')
output AZURE_STORAGE_ACCOUNT_NAME string = storage.name

@description('Private participant data container for agent grounding.')
output APP_DATA_CONTAINER_URI string = '${storage.properties.primaryEndpoints.blob}${dataContainer.name}'

@description('Search endpoint when included, otherwise empty.')
output AZURE_SEARCH_ENDPOINT string = includeSearch ? 'https://srch-${suffix}.search.windows.net' : ''
