targetScope = 'resourceGroup'

@description('The destination environment, never a copied source environment.')
@minLength(1)
@maxLength(64)
param environmentName string

@description('Repository in the foundation registry containing an already published real viewer image.')
@minLength(1)
param imageRepository string

@description('Actual immutable SHA-256 manifest digest, without the sha256: prefix. No first-image default.')
@minLength(64)
@maxLength(64)
param imageDigest string

@description('Optional business-facing display name.')
param displayName string = ''

@description('Actual project endpoint returned by the completed coach/learner project producer, paired with agent name.')
param foundryProjectEndpoint string = ''

@description('Actual named agent returned by successful scenario initialization, paired with project endpoint.')
param foundryAgentName string = ''

@description('Initialized genuine secrets: objects with name, environmentVariable and secretName; never service keys.')
param secretReferences array = []

@description('Show the foundation scenario event queue; set only when the foundation includes it.')
param includeQueue bool = false

@description('The region the foundation was deployed to.')
param region string

@description('Regions where at least one resource or model in this hack is not available.')
var blockedRegions = loadJsonContent('blocked-regions.json')
var location = contains(blockedRegions, toLower(region)) ? fail('This hack cannot be deployed to ${region}. Blocked regions: ${join(blockedRegions, ', ')}') : toLower(region)

@description('One stable suffix shared with the group-scoped foundation.')
var suffix = uniqueString(resourceGroup().id)

@description('Literal reference-only tags; export.py removes SecurityControl for delivery.')
var tags = {
  SecurityControl: 'Ignore'
  'azd-env-name': environmentName
  'azd-service-name': 'viewer'
}

@description('Secret environment bindings kept separate so the common configuration remains non-secret.')
var secretEnvironment = [for secret in secretReferences: {
  name: secret.environmentVariable
  secretRef: secret.name
}]

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' existing = {
  name: 'id-app-${suffix}'
}

resource registry 'Microsoft.ContainerRegistry/registries@2025-11-01' existing = {
  name: 'acr${suffix}'
}

resource storage 'Microsoft.Storage/storageAccounts@2025-06-01' existing = {
  name: 'st${suffix}'
}

resource appEnvironment 'Microsoft.App/managedEnvironments@2025-07-01' existing = {
  name: 'cae-${suffix}'
}

resource insights 'Microsoft.Insights/components@2020-02-02' existing = {
  name: 'appi-${suffix}'
}

resource vault 'Microsoft.KeyVault/vaults@2025-05-01' existing = if (!empty(secretReferences)) {
  name: 'kv-${suffix}'
}

resource viewer 'Microsoft.App/containerApps@2025-07-01' = {
  name: 'app-${suffix}'
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${identity.id}': {}
    }
  }
  properties: {
    environmentId: appEnvironment.id
    workloadProfileName: 'Consumption'
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true
        allowInsecure: false
        targetPort: 8080
        transport: 'auto'
      }
      registries: [
        {
          server: registry.properties.loginServer
          identity: identity.id
        }
      ]
      secrets: [for secret in secretReferences: {
        name: secret.name
        keyVaultUrl: '${vault!.properties.vaultUri}secrets/${secret.secretName}'
        identity: identity.id
      }]
    }
    template: {
      containers: [
        {
          name: 'viewer'
          image: '${registry.properties.loginServer}/${imageRepository}@sha256:${imageDigest}'
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
          env: concat([
            {
              name: 'ASPNETCORE_ENVIRONMENT'
              value: 'Production'
            }
            {
              name: 'AZURE_CLIENT_ID'
              value: identity.properties.clientId
            }
            {
              name: 'APP_ACCOUNTS_BLOB_URI'
              value: '${storage.properties.primaryEndpoints.blob}app-accounts/accounts.json'
            }
            {
              name: 'APP_SESSION_KEYS_BLOB_URI'
              value: '${storage.properties.primaryEndpoints.blob}app-session-keys/keys.xml'
            }
            {
              name: 'APP_DATA_CONTAINER_URI'
              value: '${storage.properties.primaryEndpoints.blob}scenario-data'
            }
            {
              name: 'APP_QUEUE_URI'
              value: includeQueue ? '${storage.properties.primaryEndpoints.queue}scenario-events' : ''
            }
            {
              name: 'APP_DISPLAY_NAME'
              value: displayName
            }
            {
              name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
              value: insights.properties.ConnectionString
            }
            {
              name: 'APP_FOUNDRY_PROJECT_ENDPOINT'
              value: foundryProjectEndpoint
            }
            {
              name: 'APP_FOUNDRY_AGENT_NAME'
              value: foundryAgentName
            }
          ], secretEnvironment)
        }
      ]
      scale: {
        minReplicas: 0
        maxReplicas: 3
        rules: [
          {
            name: 'http'
            http: {
              metadata: {
                concurrentRequests: '10'
              }
            }
          }
        ]
      }
    }
  }
}

@description('Actual viewer HTTPS URL, available only after the viewer producer is deployed.')
output APP_PUBLIC_URL string = 'https://${viewer.properties.configuration.ingress.fqdn}'

@description('Viewer resource ID for revision and managed-identity runtime verification.')
output AZURE_CONTAINER_APP_ID string = viewer.id
