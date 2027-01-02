targetScope = 'resourceGroup'

// One private Blob container for work that agents share or must do only once (P15 blackboard, P14 event claims).
// The runner gets Storage Blob Data Contributor on this container only.

param storageName string

@description('Container for shared state.')
param containerName string = 'agent-state'

@description('Identity that runs the agent code: the app identity, or the deploying person for agent-only hacks.')
param runnerPrincipalId string

@allowed(['ServicePrincipal', 'User'])
param runnerPrincipalType string = 'ServicePrincipal'

var blobContributor = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'ba92f5b4-2d11-453d-a403-e96b0029c9fe')

resource storage 'Microsoft.Storage/storageAccounts@2025-06-01' existing = {
  name: storageName
}

resource blobs 'Microsoft.Storage/storageAccounts/blobServices@2025-06-01' existing = {
  parent: storage
  name: 'default'
}

resource state 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' = {
  parent: blobs
  name: containerName
  properties: {
    publicAccess: 'None'
  }
}

resource runnerState 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(state.id, runnerPrincipalId, blobContributor)
  scope: state
  properties: {
    principalId: runnerPrincipalId
    principalType: runnerPrincipalType
    roleDefinitionId: blobContributor
  }
}

output containerName string = state.name
output containerUri string = '${storage.properties.primaryEndpoints.blob}${state.name}'
