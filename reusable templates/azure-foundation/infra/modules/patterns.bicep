targetScope = 'resourceGroup'

// Pattern add-ons for the base: one module call in main.bicep and agents.bicep. Every switch is off by default, so a
// hack that names no pattern gets exactly the base. The per-pattern switch values are in reusable templates/pattern-deployments.

param location string

param suffix string

param foundryName string

param foundryPrincipalId string

param projectName string

param createProject bool

param projectPrincipalId string = ''

param projectEndpoint string = ''

param storageName string

param insightsName string

param deployerPrincipalId string

@description('Identity that runs the agent code: the app identity, or the deploying person for agent-only hacks.')
param runnerPrincipalId string

@allowed(['ServicePrincipal', 'User'])
param runnerPrincipalType string

param includeSearch bool = false

param searchName string = ''

param searchPrincipalId string = ''

@description('Switches for pattern-access.bicep.')
param patternAccess string[] = []

param includeAgentState bool = false

@description('P14 only. Coach and reference deployments; learners build their own Function.')
param includeEventFunction bool = false

param createEventSubscription bool = false

param agentName string = ''

param agentVersion string = ''

param includeGithubIdentity bool = false

@description('owner/name of the repository that may sign in. Required with includeGithubIdentity.')
param githubRepository string = ''

param githubBranch string = 'main'

param githubMonitoringAccess bool = false

param environmentName string

var stateContainer = 'agent-state'

module access 'pattern-access.bicep' = if (!empty(patternAccess)) {
  name: 'pattern-access'
  params: {
    switches: patternAccess
    deployerPrincipalId: deployerPrincipalId
    foundryName: foundryName
    projectName: projectName
    createProject: createProject
    projectPrincipalId: projectPrincipalId
    foundryPrincipalId: foundryPrincipalId
    insightsName: insightsName
    includeSearch: includeSearch
    searchName: searchName
    searchPrincipalId: searchPrincipalId
  }
}

module state 'agent-state.bicep' = if (includeAgentState || includeEventFunction) {
  name: 'agent-state'
  params: {
    storageName: storageName
    containerName: stateContainer
    runnerPrincipalId: runnerPrincipalId
    runnerPrincipalType: runnerPrincipalType
  }
}

module eventFunction 'event-function.bicep' = if (includeEventFunction) {
  name: 'event-function'
  params: {
    location: location
    suffix: suffix
    storageName: storageName
    foundryName: foundryName
    projectName: projectName
    createProject: createProject
    projectEndpoint: projectEndpoint
    insightsName: insightsName
    agentName: agentName
    agentVersion: agentVersion
    stateContainer: stateContainer
    createEventSubscription: createEventSubscription
    environmentName: environmentName
  }
  dependsOn: [
    state
  ]
}

module githubIdentity 'github-identity.bicep' = if (includeGithubIdentity) {
  name: 'github-identity'
  params: {
    repository: githubRepository
    branch: githubBranch
    location: location
    suffix: suffix
    foundryName: foundryName
    projectName: projectName
    createProject: createProject
    insightsName: insightsName
    monitoringAccess: githubMonitoringAccess
    environmentName: environmentName
  }
}

output AZURE_AGENT_STATE_CONTAINER string = includeAgentState || includeEventFunction ? stateContainer : ''
output AZURE_FUNCTION_APP_NAME string = includeEventFunction ? eventFunction!.outputs.functionAppName : ''
output AZURE_GITHUB_CLIENT_ID string = includeGithubIdentity ? githubIdentity!.outputs.clientId : ''
