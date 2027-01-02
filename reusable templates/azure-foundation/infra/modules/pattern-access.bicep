targetScope = 'resourceGroup'

// Roles only: no new service, no keys. Each switch is one row of the pattern pages' "Resources and roles" lines.
// Unknown switches are refused. Compiled and policy-checked like the rest of the base.

@description('Switches to turn on: agentPublisher, projectModelAccess, searchModelAccess, foundrySearchAccess, traceAccess.')
param switches string[] = []

@description('Object ID of the signed-in deploying person.')
param deployerPrincipalId string

param foundryName string

@description('Project name. Only used when createProject is true.')
param projectName string

@description('False when learners create their own project; project-scoped roles then move to the Foundry resource.')
param createProject bool = true

@description('Project identity; empty when there is no project.')
param projectPrincipalId string = ''

@description('System identity of the Foundry resource.')
param foundryPrincipalId string

param insightsName string

param includeSearch bool = false

@description('Search service name; empty without Search.')
param searchName string = ''

@description('Search system identity; empty without Search.')
param searchPrincipalId string = ''

var known = [
  'agentPublisher'
  'projectModelAccess'
  'searchModelAccess'
  'foundrySearchAccess'
  'traceAccess'
]
var unknown = filter(switches, item => !contains(known, item))
var checked = empty(unknown) ? true : fail('Unknown pattern access switch: ${join(unknown, ', ')}. Use ${join(known, ', ')}.')

var has = {
  agentPublisher: checked && contains(switches, 'agentPublisher')
  projectModelAccess: checked && contains(switches, 'projectModelAccess')
  searchModelAccess: checked && contains(switches, 'searchModelAccess')
  foundrySearchAccess: checked && contains(switches, 'foundrySearchAccess')
  traceAccess: checked && contains(switches, 'traceAccess')
}

var roles = {
  foundryUser: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '53ca6127-db72-4b80-b1b0-d745d6d5456d')
  foundryProjectManager: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'eadc314b-1a2d-4efa-be10-5d325db5065e')
  cognitiveServicesUser: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'a97b65f3-24c7-4388-baec-2e87135dc908')
  searchServiceContributor: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '7ca78c08-252a-4471-8644-bb5ff32d4ba0')
  searchIndexDataContributor: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '8ebe5a00-799e-43f5-93ac-243d3dce84a7')
  searchIndexDataReader: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '1407120a-92aa-4202-b7e9-c0e197c71c8f')
  reader: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'acdd72a7-3385-48ef-bd42-f606fba81ae7')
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

resource search 'Microsoft.Search/searchServices@2025-05-01' existing = if (includeSearch) {
  name: searchName
}

// Publishing a hosted agent needs Foundry Project Manager for the person who publishes it.
resource publisherOnProject 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (has.agentPublisher && createProject) {
  name: guid(project.id, deployerPrincipalId, roles.foundryProjectManager)
  scope: project
  properties: {
    principalId: deployerPrincipalId
    principalType: 'User'
    roleDefinitionId: roles.foundryProjectManager
  }
}

resource publisherOnAccount 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (has.agentPublisher && !createProject) {
  name: guid(foundry.id, deployerPrincipalId, roles.foundryProjectManager)
  scope: foundry
  properties: {
    principalId: deployerPrincipalId
    principalType: 'User'
    roleDefinitionId: roles.foundryProjectManager
  }
}

resource projectUsesModels 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (has.projectModelAccess && createProject) {
  name: guid(foundry.id, projectPrincipalId, roles.foundryUser)
  scope: foundry
  properties: {
    principalId: projectPrincipalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.foundryUser
  }
}

// Search calls the embedding model with its own identity. Cognitive Services User is the narrowest role that allows it.
resource searchUsesModels 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (has.searchModelAccess && includeSearch) {
  name: guid(foundry.id, searchPrincipalId, roles.cognitiveServicesUser)
  scope: foundry
  properties: {
    principalId: searchPrincipalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.cognitiveServicesUser
  }
}

resource personManagesSearch 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (has.searchModelAccess && includeSearch) {
  name: guid(search.id, deployerPrincipalId, roles.searchServiceContributor)
  scope: search
  properties: {
    principalId: deployerPrincipalId
    principalType: 'User'
    roleDefinitionId: roles.searchServiceContributor
  }
}

resource personReadsSearch 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (has.searchModelAccess && includeSearch) {
  name: guid(search.id, deployerPrincipalId, roles.searchIndexDataReader)
  scope: search
  properties: {
    principalId: deployerPrincipalId
    principalType: 'User'
    roleDefinitionId: roles.searchIndexDataReader
  }
}

resource foundryManagesSearch 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (has.foundrySearchAccess && includeSearch) {
  name: guid(search.id, foundryPrincipalId, roles.searchServiceContributor)
  scope: search
  properties: {
    principalId: foundryPrincipalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.searchServiceContributor
  }
}

resource foundryWritesSearch 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (has.foundrySearchAccess && includeSearch) {
  name: guid(search.id, foundryPrincipalId, roles.searchIndexDataContributor)
  scope: search
  properties: {
    principalId: foundryPrincipalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.searchIndexDataContributor
  }
}

resource projectReadsInsights 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (has.traceAccess && createProject) {
  name: guid(insights.id, projectPrincipalId, roles.reader)
  scope: insights
  properties: {
    principalId: projectPrincipalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.reader
  }
}

resource projectMonitorsInsights 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (has.traceAccess && createProject) {
  name: guid(insights.id, projectPrincipalId, roles.monitoringReader)
  scope: insights
  properties: {
    principalId: projectPrincipalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roles.monitoringReader
  }
}

resource personMonitorsInsights 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (has.traceAccess) {
  name: guid(insights.id, deployerPrincipalId, roles.monitoringReader)
  scope: insights
  properties: {
    principalId: deployerPrincipalId
    principalType: 'User'
    roleDefinitionId: roles.monitoringReader
  }
}
