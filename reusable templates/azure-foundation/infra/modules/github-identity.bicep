targetScope = 'resourceGroup'

// Lets a GitHub workflow test and publish an agent without a stored secret (E5 release gate, L4 reviewed update).
// Only the reviewed repository and branch can sign in. The workflow itself must still wait for a person to publish.

@description('Repository as owner/name. Required when this module is used.')
@minLength(3)
param repository string

@description('Only this branch can sign in.')
param branch string = 'main'

param location string

param suffix string

param foundryName string

@description('Project name. Only used when createProject is true.')
param projectName string

param createProject bool = true

param insightsName string

@description('L4 reads feedback from Application Insights.')
param monitoringAccess bool = false

param environmentName string

@description('Reference-only tags; export.py removes SecurityControl for delivery.')
var tags = {
  SecurityControl: 'Ignore'
  'azd-env-name': environmentName
}

var parts = split(repository, '/')
var checked = length(parts) == 2 && !empty(parts[0]) && !empty(parts[1]) ? true : fail('The repository must be owner/name, for example contoso/agent-release.')

var roles = {
  foundryUser: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '53ca6127-db72-4b80-b1b0-d745d6d5456d')
  monitoringReader: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '43d0d8ad-25c7-4714-9337-8ba259a9fe05')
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

resource github 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' = {
  name: 'id-github-${suffix}'
  location: location
  tags: tags
}

resource signIn 'Microsoft.ManagedIdentity/userAssignedIdentities/federatedIdentityCredentials@2024-11-30' = {
  parent: github
  name: 'github-${checked ? uniqueString(repository, branch) : ''}'
  properties: {
    issuer: 'https://token.actions.githubusercontent.com'
    subject: 'repo:${repository}:ref:refs/heads/${branch}'
    audiences: [
      'api://AzureADTokenExchange'
    ]
  }
}

resource usesProject 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (createProject) {
  name: guid(project.id, github.id, roles.foundryUser)
  scope: project
  properties: {
    principalId: github.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.foundryUser
  }
}

resource usesAccount 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!createProject) {
  name: guid(foundry.id, github.id, roles.foundryUser)
  scope: foundry
  properties: {
    principalId: github.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.foundryUser
  }
}

resource readsInsights 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (monitoringAccess) {
  name: guid(insights.id, github.id, roles.monitoringReader)
  scope: insights
  properties: {
    principalId: github.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.monitoringReader
  }
}

@description('Client ID for the workflow variable AZURE_CLIENT_ID. Not a secret.')
output clientId string = github.properties.clientId

output identityId string = github.id
