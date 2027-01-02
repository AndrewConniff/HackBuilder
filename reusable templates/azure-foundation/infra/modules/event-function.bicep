targetScope = 'resourceGroup'

// P14 event-driven agent: a Blob event starts a Flex Consumption (FC1) Function that calls one Foundry agent once.
// Coach and reference deployments only: Functions are learner-built resources, so learner exports never include this.
// Create the event subscription on a second run, after the function code is deployed.

param location string

param suffix string

param storageName string

param foundryName string

@description('Project name. Only used when createProject is true.')
param projectName string

param createProject bool = true

@description('Project endpoint; empty without a project.')
param projectEndpoint string = ''

param insightsName string

@description('Agent the function calls. The deploy step creates it.')
param agentName string = ''

@description('Pinned agent version; empty means the newest, which lets an unreviewed draft reach users.')
param agentVersion string = ''

@description('Container for claim and result files. Shared with the agent-state module.')
param stateContainer string = 'agent-state'

@description('Only files that arrive in this container start the agent.')
param watchContainer string = 'scenario-data'

@description('Name of the function inside the deployed code.')
param functionName string = 'blob_created'

@description('Turn on after the function code is deployed. Event Grid checks that the function exists.')
param createEventSubscription bool = false

param environmentName string

@description('Reference-only tags; export.py removes SecurityControl for delivery.')
var tags = {
  SecurityControl: 'Ignore'
  'azd-env-name': environmentName
}

var deployContainer = 'function-deploy'

var roles = {
  foundryUser: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '53ca6127-db72-4b80-b1b0-d745d6d5456d')
  blobOwner: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'b7e6dc6d-f1e8-4753-8033-0f276bb0955b')
}

resource storage 'Microsoft.Storage/storageAccounts@2025-06-01' existing = {
  name: storageName
}

resource blobs 'Microsoft.Storage/storageAccounts/blobServices@2025-06-01' existing = {
  parent: storage
  name: 'default'
}

resource foundry 'Microsoft.CognitiveServices/accounts@2025-06-01' existing = {
  name: foundryName
}

resource project 'Microsoft.CognitiveServices/accounts/projects@2025-06-01' existing = {
  parent: foundry
  name: projectName
}

resource insights 'Microsoft.Insights/components@2020-02-02' existing = {
  name: insightsName
}

resource deployment 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' = {
  parent: blobs
  name: deployContainer
  properties: {
    publicAccess: 'None'
  }
}

resource plan 'Microsoft.Web/serverfarms@2024-04-01' = {
  name: 'plan-${suffix}'
  location: location
  tags: tags
  kind: 'functionapp'
  sku: {
    name: 'FC1'
    tier: 'FlexConsumption'
  }
  properties: {
    reserved: true
  }
}

resource site 'Microsoft.Web/sites@2024-04-01' = {
  name: 'func-${suffix}'
  location: location
  tags: tags
  kind: 'functionapp,linux'
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    serverFarmId: plan.id
    httpsOnly: true
    functionAppConfig: {
      deployment: {
        storage: {
          type: 'blobContainer'
          value: '${storage.properties.primaryEndpoints.blob}${deployment.name}'
          authentication: {
            type: 'SystemAssignedIdentity'
          }
        }
      }
      scaleAndConcurrency: {
        maximumInstanceCount: 10
        instanceMemoryMB: 512
      }
      runtime: {
        name: 'python'
        version: '3.11'
      }
    }
    siteConfig: {
      appSettings: [
        { name: 'AzureWebJobsStorage__accountName', value: storage.name }
        { name: 'FOUNDRY_PROJECT_ENDPOINT', value: projectEndpoint }
        { name: 'AGENT_NAME', value: agentName }
        { name: 'AGENT_VERSION', value: agentVersion }
        { name: 'STATE_ACCOUNT_URL', value: 'https://${storage.name}.blob.${environment().suffixes.storage}' }
        { name: 'STATE_CONTAINER', value: stateContainer }
        { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: insights.properties.ConnectionString }
      ]
    }
  }
}

// The function's host keeps its own files in the account, so the role is Owner, as the policy table says for Functions.
// The condition keeps the reserved coach-only and held-back containers out of its reach.
resource hostStorage 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(storage.id, site.id, roles.blobOwner)
  scope: storage
  properties: {
    principalId: site.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.blobOwner
    conditionVersion: '2.0'
    condition: '''((!(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read'}) AND !(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/write'}) AND !(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/add/action'}) AND !(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/delete'}) AND !(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/move/action'})) OR (@Resource[Microsoft.Storage/storageAccounts/blobServices/containers:name] StringNotEquals 'coach-protected' AND @Resource[Microsoft.Storage/storageAccounts/blobServices/containers:name] StringNotEquals 'challenge-heldback'))'''
  }
}

resource usesProject 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (createProject) {
  name: guid(project.id, site.id, roles.foundryUser)
  scope: project
  properties: {
    principalId: site.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.foundryUser
  }
}

resource usesAccount 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!createProject) {
  name: guid(foundry.id, site.id, roles.foundryUser)
  scope: foundry
  properties: {
    principalId: site.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.foundryUser
  }
}

resource blobEvents 'Microsoft.EventGrid/systemTopics@2025-02-15' = {
  name: 'evgt-${suffix}'
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    source: storage.id
    topicType: 'Microsoft.Storage.StorageAccounts'
  }
}

resource startsAgent 'Microsoft.EventGrid/systemTopics/eventSubscriptions@2025-02-15' = if (createEventSubscription) {
  parent: blobEvents
  name: 'blob-created'
  properties: {
    destination: {
      endpointType: 'AzureFunction'
      properties: {
        resourceId: '${site.id}/functions/${functionName}'
        maxEventsPerBatch: 1
        preferredBatchSizeInKilobytes: 64
      }
    }
    filter: {
      includedEventTypes: [
        'Microsoft.Storage.BlobCreated'
      ]
      subjectBeginsWith: '/blobServices/default/containers/${watchContainer}/'
    }
    retryPolicy: {
      maxDeliveryAttempts: 30
      eventTimeToLiveInMinutes: 1440
    }
  }
}

output functionAppName string = site.name
output functionAppId string = site.id
