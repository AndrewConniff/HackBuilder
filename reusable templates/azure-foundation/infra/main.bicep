targetScope = 'resourceGroup'

@description('The destination azd environment name, not a source scenario name.')
@minLength(1)
@maxLength(64)
param environmentName string

@description('Object ID of the signed-in deploying user, resolved by azd.')
@minLength(1)
param deployerPrincipalId string

@description('Region fixed by the current FBC reference resource policy.')
var location = 'westus3'

@description('One stable suffix for resources in the destination group.')
var suffix = uniqueString(resourceGroup().id)

@description('Reference-only tags. Remove SecurityControl when producing delivery ARM.')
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
  sku: {
    name: 'Basic'
  }
  properties: {
    adminUserEnabled: false
    anonymousPullEnabled: false
    roleAssignmentMode: 'LegacyRegistryPermissions'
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
