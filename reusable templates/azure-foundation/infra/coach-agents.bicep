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
    region: location
  }
}

output APP_FOUNDRY_PROJECT_ENDPOINT string = solution.outputs.APP_FOUNDRY_PROJECT_ENDPOINT
output AZURE_FOUNDRY_MODEL_DEPLOYMENT_NAME string = solution.outputs.AZURE_FOUNDRY_MODEL_DEPLOYMENT_NAME
output AZURE_STORAGE_ACCOUNT_NAME string = solution.outputs.AZURE_STORAGE_ACCOUNT_NAME
output APP_DATA_CONTAINER_URI string = solution.outputs.APP_DATA_CONTAINER_URI
