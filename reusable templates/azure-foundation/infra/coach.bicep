targetScope = 'resourceGroup'

@description('Destination environment name.')
@minLength(1)
param environmentName string

@description('Scenario-specific coach project name beneath the foundation account.')
@minLength(2)
@maxLength(64)
param projectName string

@description('Scenario-specific model deployment name consumed by the agent initializer.')
@minLength(1)
param modelDeploymentName string

@description('Capacity in verified 1,000 TPM units; 10 is 10,000 TPM and 50 is the policy cap.')
@allowed([10, 20, 30, 40, 50])
param modelCapacity int = 10

@description('The region the foundation was deployed to.')
param region string

@description('Regions where at least one resource or model in this hack is not available.')
var blockedRegions = loadJsonContent('blocked-regions.json')
var location = contains(blockedRegions, toLower(region)) ? fail('This hack cannot be deployed to ${region}. Blocked regions: ${join(blockedRegions, ', ')}') : toLower(region)

@description('One stable group suffix shared with foundation and viewer.')
var suffix = uniqueString(resourceGroup().id)

@description('Literal reference-only tags; export.py removes SecurityControl for delivery.')
var tags = {
  SecurityControl: 'Ignore'
  'azd-env-name': environmentName
}

@description('Foundry User permits project data operations; not a substitute for control-plane administration.')
var foundryUser = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '53ca6127-db72-4b80-b1b0-d745d6d5456d')

resource foundry 'Microsoft.CognitiveServices/accounts@2025-06-01' existing = {
  name: 'ai-${suffix}'
}

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' existing = {
  name: 'id-app-${suffix}'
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
  // Serialize writes to the shared Foundry parent; concurrent model/project writes can conflict.
  dependsOn: [
    model
  ]
}

resource model 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: foundry
  name: modelDeploymentName
  tags: tags
  sku: {
    name: 'GlobalStandard'
    capacity: modelCapacity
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

resource appProject 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(project.id, identity.id, foundryUser)
  scope: project
  properties: {
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: foundryUser
  }
}

@description('Actual project endpoint from the provider, never constructed from an assumed hostname.')
output APP_FOUNDRY_PROJECT_ENDPOINT string = project.properties.endpoints['AI Foundry API']

@description('Actual project resource ID for scenario tools, initialization and access verification.')
output AZURE_FOUNDRY_PROJECT_ID string = project.id

@description('Actual project managed identity principal ID; tools need separately reviewed resource-scoped grants.')
output AZURE_FOUNDRY_PROJECT_PRINCIPAL_ID string = project.identity.principalId

@description('Actual approved model deployment name for the scenario-owned agent initializer.')
output AZURE_FOUNDRY_MODEL_DEPLOYMENT_NAME string = model.name
