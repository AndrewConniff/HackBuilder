targetScope = 'resourceGroup'

// Coach entry point: the full finished solution in the coach's own resource group. Nothing is shared with
// learner teams. Unlike the learner template it always creates the Foundry project and accepts the finished agent.

@description('Destination environment name; azd supplies it, delivery uses the resource group name.')
@minLength(1)
@maxLength(64)
param environmentName string = toLower(resourceGroup().name)

@description('Object ID of the signed-in deploying coach.')
@minLength(1)
param deployerPrincipalId string = deployer().objectId

@description('Names of genuinely required external secrets. Empty means no Key Vault; never list Azure service keys.')
param requiredSecretNames string[] = []

@description('Add a Storage Queue on the same account only when the scenario has events.')
param includeQueue bool = false

@allowed(['Basic', 'Standard'])
param registrySku string = 'Basic'

@description('Project name beneath the coach Foundry account.')
@minLength(2)
@maxLength(64)
param projectName string = 'hack'

@description('Add a basic AI Search service and connection only when the scenario retrieves over an index.')
param includeSearch bool = false

@allowed(['basic', 'standard'])
param searchSku string = 'basic'

@description('Published app image digest without sha256:. Empty on the first run; the deploy script supplies it.')
param imageDigest string = ''

param imageRepository string = 'hack-app'

param displayName string = ''

@description('The finished agent created by the deploy script.')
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

module solution 'main.bicep' = {
  name: 'coach-solution'
  params: {
    environmentName: environmentName
    deployerPrincipalId: deployerPrincipalId
    requiredSecretNames: requiredSecretNames
    includeQueue: includeQueue
    registrySku: registrySku
    includeProject: true
    projectName: projectName
    includeSearch: includeSearch
    searchSku: searchSku
    imageDigest: imageDigest
    imageRepository: imageRepository
    displayName: displayName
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
output APP_PUBLIC_URL string = solution.outputs.APP_PUBLIC_URL
output AZURE_STORAGE_ACCOUNT_NAME string = solution.outputs.AZURE_STORAGE_ACCOUNT_NAME
output AZURE_AGENT_STATE_CONTAINER string = solution.outputs.AZURE_AGENT_STATE_CONTAINER
output AZURE_FUNCTION_APP_NAME string = solution.outputs.AZURE_FUNCTION_APP_NAME
output AZURE_GITHUB_CLIENT_ID string = solution.outputs.AZURE_GITHUB_CLIENT_ID
output AZURE_CONTAINER_REGISTRY_NAME string = solution.outputs.AZURE_CONTAINER_REGISTRY_NAME
output AZURE_CONTAINER_APPS_ENVIRONMENT_ID string = solution.outputs.AZURE_CONTAINER_APPS_ENVIRONMENT_ID
output APP_ACCOUNTS_BLOB_URI string = solution.outputs.APP_ACCOUNTS_BLOB_URI
output APP_DATA_CONTAINER_URI string = solution.outputs.APP_DATA_CONTAINER_URI
