targetScope = 'resourceGroup'

// Complete Foundry setup shared by app and agent hacks: models, project, connections and access.
// Account, storage and Application Insights already exist; this module connects them.

param foundryName string
param projectName string
param location string
param environmentName string
param storageName string
param insightsName string
param deployerPrincipalId string

@description('App managed identity object ID; empty for agent-only hacks.')
param appPrincipalId string = ''

param includeSearch bool = false

@description('Create the project, its connections and access. Off when learners create their own project; the models stay.')
param createProject bool = true

@allowed(['basic', 'standard'])
param searchSku string = 'basic'

@description('Reference-only tags; export.py removes SecurityControl for delivery.')
var tags = {
  SecurityControl: 'Ignore'
  'azd-env-name': environmentName
}

// The newest full GPT per region, pinned for this hack by scripts/default_model.py.
var defaultModel = loadJsonContent('default-model.json')
var chatChoice = defaultModel.regions[?location] ?? defaultModel.default

var roles = {
  foundryUser: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '53ca6127-db72-4b80-b1b0-d745d6d5456d')
  blobReader: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1')
  blobContributor: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'ba92f5b4-2d11-453d-a403-e96b0029c9fe')
  searchReader: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '1407120a-92aa-4202-b7e9-c0e197c71c8f')
  searchContributor: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '8ebe5a00-799e-43f5-93ac-243d3dce84a7')
}

resource foundry 'Microsoft.CognitiveServices/accounts@2025-06-01' existing = {
  name: foundryName
}

resource storage 'Microsoft.Storage/storageAccounts@2025-06-01' existing = {
  name: storageName
}

resource blobs 'Microsoft.Storage/storageAccounts/blobServices@2025-06-01' existing = {
  parent: storage
  name: 'default'
}

resource dataContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' existing = {
  parent: blobs
  name: 'scenario-data'
}

resource insights 'Microsoft.Insights/components@2020-02-02' existing = {
  name: insightsName
}

resource chatModel 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: foundry
  name: chatChoice.name
  tags: tags
  sku: {
    name: 'GlobalStandard'
    capacity: 50
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: chatChoice.name
      version: chatChoice.version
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

resource project 'Microsoft.CognitiveServices/accounts/projects@2025-06-01' = if (createProject) {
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

// Foundry's tracing connection accepts only the Application Insights connection string.
resource tracing 'Microsoft.CognitiveServices/accounts/projects/connections@2025-06-01' = if (createProject) {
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

resource dataConnection 'Microsoft.CognitiveServices/accounts/projects/connections@2025-06-01' = if (createProject) {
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
  name: 'srch-${uniqueString(resourceGroup().id)}'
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

resource searchConnection 'Microsoft.CognitiveServices/accounts/projects/connections@2025-06-01' = if (includeSearch && createProject) {
  parent: project
  name: 'ai-search'
  properties: {
    category: 'CognitiveSearch'
    target: 'https://srch-${uniqueString(resourceGroup().id)}.search.windows.net'
    authType: 'AAD'
    metadata: {
      ApiType: 'Azure'
      ResourceId: search.id
      location: location
    }
  }
}

resource projectData 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (createProject) {
  name: guid(dataContainer.id, project.id, roles.blobReader)
  scope: dataContainer
  properties: {
    principalId: project!.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.blobReader
  }
}

// Foundry writes agent file uploads to the connected storage account with the project identity, so reading one
// container is not enough (else: 403 ResourceMsiTokenDoesntHavePermissionsOnStorage). The condition keeps the
// reserved coach-only and held-back containers out of its reach whether or not a hack creates them.
resource projectStorage 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (createProject) {
  name: guid(storage.id, project.id, roles.blobContributor)
  scope: storage
  properties: {
    principalId: project!.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.blobContributor
    conditionVersion: '2.0'
    condition: '''((!(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read'}) AND !(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/write'}) AND !(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/add/action'}) AND !(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/delete'}) AND !(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/move/action'})) OR (@Resource[Microsoft.Storage/storageAccounts/blobServices/containers:name] StringNotEquals 'coach-protected' AND @Resource[Microsoft.Storage/storageAccounts/blobServices/containers:name] StringNotEquals 'challenge-heldback'))'''
  }
}

resource appProject 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(appPrincipalId) && createProject) {
  name: guid(project.id, appPrincipalId, roles.foundryUser)
  scope: project
  properties: {
    principalId: appPrincipalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.foundryUser
  }
}

// When learners create the project, the app identity still has to be able to call the agent they build there. Foundry
// User on the account covers every project beneath it; without this the app connects but every call is refused.
resource appAccount 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(appPrincipalId) && !createProject) {
  name: guid(foundry.id, appPrincipalId, roles.foundryUser)
  scope: foundry
  properties: {
    principalId: appPrincipalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.foundryUser
  }
}

resource projectSearch 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (includeSearch && createProject) {
  name: guid('srch-${uniqueString(resourceGroup().id)}', project.id, roles.searchReader)
  scope: search
  properties: {
    principalId: project!.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.searchReader
  }
}

resource userSearch 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (includeSearch) {
  name: guid('srch-${uniqueString(resourceGroup().id)}', deployerPrincipalId, roles.searchContributor)
  scope: search
  properties: {
    principalId: deployerPrincipalId
    principalType: 'User'
    roleDefinitionId: roles.searchContributor
  }
}

resource searchData 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (includeSearch) {
  name: guid(dataContainer.id, 'srch-${uniqueString(resourceGroup().id)}', roles.blobReader)
  scope: dataContainer
  properties: {
    principalId: search!.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.blobReader
  }
}

output projectEndpoint string = createProject ? project!.properties.endpoints['AI Foundry API'] : ''
output projectId string = createProject ? project.id : ''
output chatDeploymentName string = chatModel.name
output embeddingDeploymentName string = embeddingModel.name
output projectPrincipalId string = createProject ? project!.identity.principalId : ''
output searchName string = includeSearch ? search.name : ''
output searchPrincipalId string = includeSearch ? search!.identity.principalId : ''
