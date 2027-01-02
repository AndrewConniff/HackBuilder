targetScope = 'resourceGroup'

// Coach entry point for agent-only hacks: the coach's own Foundry setup, never shared with learner teams.
// Assembly installs this as infra/coach.bicep beside the agents template, which becomes main.bicep.

@minLength(1)
@maxLength(64)
param environmentName string = toLower(resourceGroup().name)

@description('Object ID of the signed-in deploying coach.')
@minLength(1)
param deployerPrincipalId string = deployer().objectId

@minLength(2)
@maxLength(64)
param projectName string = 'agents'

param includeSearch bool = false

@allowed(['basic', 'standard'])
param searchSku string = 'basic'

param foundryAgentName string = ''

@description('Pattern access switches: agentPublisher, projectModelAccess, searchModelAccess, foundrySearchAccess, traceAccess.')
param patternAccess string[] = []

param includeAgentState bool = false

@description('P14: Event Grid topic and a Flex Consumption Function. The coach runs the full solution, so this is allowed here.')
param includeEventFunction bool = false

param createEventSubscription bool = false

param agentVersion string = ''

param includeGithubIdentity bool = false

param githubRepository string = ''

param githubBranch string = 'main'

param githubMonitoringAccess bool = false
@description('Azure region to deploy to. Regions listed in blocked-regions.json are refused.')
@metadata({ azd: { type: 'location' } })
param region string

var blockedRegions = loadJsonContent('blocked-regions.json')
var location = contains(blockedRegions, toLower(region)) ? fail('This hack cannot be deployed to ${region}. Blocked regions: ${join(blockedRegions, ', ')}') : toLower(region)

module solution 'agents.bicep' = {
  name: 'coach-solution'
  params: {
    environmentName: environmentName
    deployerPrincipalId: deployerPrincipalId
    projectName: projectName
    includeSearch: includeSearch
    searchSku: searchSku
    foundryAgentName: foundryAgentName
    patternAccess: patternAccess
    includeAgentState: includeAgentState
    includeEventFunction: includeEventFunction
    createEventSubscription: createEventSubscription
    agentVersion: agentVersion
    includeGithubIdentity: includeGithubIdentity
    githubRepository: githubRepository
    githubBranch: githubBranch
    githubMonitoringAccess: githubMonitoringAccess
    region: location
  }
}

output APP_FOUNDRY_PROJECT_ENDPOINT string = solution.outputs.APP_FOUNDRY_PROJECT_ENDPOINT
output AZURE_FOUNDRY_MODEL_DEPLOYMENT_NAME string = solution.outputs.AZURE_FOUNDRY_MODEL_DEPLOYMENT_NAME
output AZURE_STORAGE_ACCOUNT_NAME string = solution.outputs.AZURE_STORAGE_ACCOUNT_NAME
output APP_DATA_CONTAINER_URI string = solution.outputs.APP_DATA_CONTAINER_URI
output AZURE_AGENT_STATE_CONTAINER string = solution.outputs.AZURE_AGENT_STATE_CONTAINER
output AZURE_FUNCTION_APP_NAME string = solution.outputs.AZURE_FUNCTION_APP_NAME
output AZURE_GITHUB_CLIENT_ID string = solution.outputs.AZURE_GITHUB_CLIENT_ID
