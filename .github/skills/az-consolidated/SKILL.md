---
name: az-consolidated
description: "Consolidated skill for Azure demo scenario generation: defaults, AVM-first Bicep, architecture diagrams, artifact templates, and demo guide patterns."
compatibility: Works with Claude Code, GitHub Copilot, VS Code, and any Agent Skills compatible tool.
license: MIT
metadata:
  author: petender
  version: "2.0"
  category: azure-infrastructure
---

# FBC Builder — Consolidated Skill

Single reference for all agents. Covers Azure defaults, Bicep patterns,
architecture diagrams, artifact templates, and demo guide generation.

For FBC Builder sequencing, approval and deployment scope, use
[the workflow contract](../hack-builder-workflow/SKILL.md). This skill supplies
technical patterns, not an alternative orchestrator.

The [mandatory allowed-resource policy](../hack-builder-workflow/references/allowed-azure-resources.md)
overrides the resource/SKU examples and defaults below. Examples are not an allowlist.
Never use an AVM default, management VM, VNet, private endpoint or hosting example to add an unlisted resource.
If a stronger security requirement cannot be met within policy, report the conflict; do not weaken security.

---

## 1. Azure Defaults

### Fictitious Company Identity - CSV Only

For imported intake, preserve its supplied fictional company identities and data provenance.
The catalog-only rules below apply when creating additional identities not present in the intake;
they do not require replacing identities already supplied in synthetic intake data.

The repository-root [fictitious company catalog](../../../fictitious_company_names.csv)
is the **only** permitted source of fictitious company names. Apply this rule
before generating business content, application branding, seed data, or
company-derived infrastructure names. It also applies to names supplied in a
prompt, examples in skills, and secondary fictitious organizations.

1. Read the actual catalog from the FBC Builder repository, even when the
   scenario workspace is external. Require the `Company Name` and `Domain Name*`
   headers. Parse CSV quoting correctly; do not split lines blindly on commas.
1. Select one valid, nonempty company entry appropriate to the scenario.
   A user-supplied company is eligible only if its complete name matches a
   valid catalog entry. Do not invent, expand, abbreviate, or substitute a
   display name from memory.
1. Reject malformed rows, including unquoted embedded commas that produce more
   than two fields. Never accept a parser's silently truncated company name.
   Report invalid rows; do not repair the catalog without user approval.
1. Record `companyName`, `companyDomain`, `companySlug`, and the source catalog
   path and record number in `01-requirements.md` and the hack package contract
   when present. Preserve the exact parsed company name and domain values.
   The catalog does not declare industries; do not invent an industry column.
1. Derive `companySlug` deterministically from the selected name: lowercase,
   replace runs of non-ASCII-alphanumeric characters with `-`, and trim outer
   hyphens. For Azure resource names, apply the existing service-specific
   character and length rules, prefixes, environment/team identifiers, and
   unique suffixes. These technical derivations are not new company names.
1. Reuse the recorded identity across app titles, chatbot instructions,
   datasets, source documents, diagrams, resource references, and every package.
   An app title may combine the exact company name with a workload label.
   A technical project slug need not include the company; do not rename
   existing projects or deployed resources merely to add branding.
1. Before handoff, verify every fictitious company display name against a
   complete valid catalog entry, verify company-derived identifiers against the
   recorded slug, and check that all packages use the same primary identity.
   Any secondary fictitious company must have its own catalog provenance.

If the catalog is missing, unreadable, malformed at the header level, or has
no eligible valid entry, stop company-dependent generation and ask the user
to restore or correct the source or choose a valid entry. Do not fall back to
an invented name or a hard-coded sample. Catalog domains are reference data,
not proof of ownership, deployable endpoints, or authorization to contact them.

### Fictitious People Identity - CSV Only

For imported intake, preserve supplied synthetic people and their provenance. The catalog-only
rules below apply to additional person identities created beyond those supplied in the intake.

The repository-root [fictitious people catalog](../../../fictitious_people_names.csv)
is the **only** permitted source of person names in sample application datasets.
This includes customers, employees, contacts, patients, clinicians, guests,
authors, approvers, and person references embedded in free text, documents,
chat examples, evaluation fixtures, screenshots, and demo scripts using that data.
Names from prompts, remembered examples, Faker, or other generators are not
alternative sources.

1. Read the actual catalog from the FBC Builder repository before generating
   person-bearing data, including when the scenario workspace is external.
   Parse CSV with UTF-8 BOM support, quoting, and Unicode preservation.
   Require the headers `FirstName`, `LastName`, `FullName`, `FirstNameNative`,
   `LastNameNative`, `FullNameNative`, `Gender`, and `Language`.
1. Select complete valid records with the expected field count and nonempty
   fields needed by the target schema. Reject and report malformed records;
   do not silently truncate values or repair the source without approval.
1. Populate full-name fields from the exact parsed `FullName`, and component
   fields from that same record's `FirstName` and `LastName`. For native-script
   names, use the corresponding `*Native` fields from the same record.
   Never recombine different records, reorder components, reconstruct a full
   name, invent nicknames or initials, transliterate, or strip diacritics.
   Store titles and roles separately from name fields.
1. Assign people deterministically to stable entity IDs. Record the catalog
   source, record numbers, selected name columns, and entity-to-record mapping
   in existing generation metadata or the supporting-artifact plan; summarize
   the selection in requirements. Keep this mapping consistent across seed
   JSON/CSV, database loaders, API fixtures, documents, and all package copies.
   Duplicate catalog names are not unique IDs; use separate stable entity IDs.
1. Use only selected catalog identities in generated person-bearing text.
   Keep first-name-only references tied to the same selected record.
   Technical usernames or identifiers may be derived deterministically, but
   must not replace the person's catalog display name. Email addresses and
   other contact data remain synthetic; a catalog name is not consent to
   identify, locate, or contact a real person.
1. Before handoff, check every person-name field and embedded person reference
   against its mapped source record and selected column, not just membership
   of separate first and last names. Verify unchanged names after seed import
   and consistency across coach, participant, learner, and demo materials.
   Report failures and block handoff until corrected.

If the source is missing, unreadable, has invalid headers, or lacks enough
eligible records for required distinct people, stop person-dependent generation
and ask the user to restore or correct the catalog or adjust the requirement.
Never fall back to invented names, anonymous name placeholders, or hard-coded
examples. Reuse valid identities only where the dataset's uniqueness rules allow.

### Industry and business-unit scope

The workflow owns optional `businessUnits` metadata and Generic exclusivity.
Record the selected industry, any supplied units, personas, outcomes and relevant handoffs
in requirements before generating the app, documents or data. Generic means a
typical industry workflow without unit targeting, not all departments. Unspecified
units are not Generic and do not require a separate selection.

Industry model examples are schema inspiration, not a required entity roster.
Adapt entities, fields, relationships, documents and acceptance prompts to the
supplied business context. Carry the same scope into the approved hack's learner and coach
content. Catalog adaptations treat source architecture as read-only guidance,
adapt the app to the imported target data, refresh technical evidence and obtain new
target design, deployment scope approval and validation; never inherit deployment state,
secrets, scopes, approvals, packages or runtime success.

### Region Selection

The mandatory resource policy permits `westus3` only. Do not present region selection
as an architecture choice. For local-only work, record provisional region/model evidence
in `generated-scenarios/{project}/00-region-availability.json`; leave unknown subscription
fields and `selectedRegion` null until validated.

Before authorized deployment preparation, confirm the user's target account,
subscription and tenant (honoring a local default-account instruction if present).
Query Azure only within explicit permission and replace provisional assumptions with live evidence.

Validate the approved region against the complete resource set, including exact model,
version, deployment type, SKU, subscription quota and live capacity. Report policy or
availability conflicts instead of silently choosing another region.

All downstream procedures must consume this evidence unchanged. Documentation
examples and historical regional availability are not deployment proof.

### Reference Tags

Use the [reference tagging rules](../az-scenario-bicep/SKILL.md#reference-tagging).
Do not assume every resource type accepts tags or that a tag is security-neutral.
The current policy does not allow the `Microsoft.Resources/tags` extension resource.

### Unique Suffix Pattern

Generate ONCE in `main.bicep`, pass to ALL modules:

```bicep
var uniqueSuffix = uniqueString(resourceGroup().id)
```

### Security Baseline

| Setting                    | Value            | Applies To                        |
| -------------------------- | ---------------- | --------------------------------- |
| `supportsHttpsTrafficOnly` | `true`           | Storage accounts                  |
| `minimumTlsVersion`        | `'TLS1_2'`       | All services                      |
| `allowBlobPublicAccess`    | `false`          | Storage accounts                  |
| `publicNetworkAccess`      | `'Enabled'`     | Data services                     |
| Authentication             | Managed Identity | Prefer over keys/strings          |
| SQL Auth                   | Azure AD-only    | `azureADOnlyAuthentication: true` |

### Naming Conventions

| Resource         | Abbreviation | Name Pattern                | Max Length |
| ---------------- | ------------ | --------------------------- | ---------- |
| Resource Group   | `rg`         | `rg-{project}-{env}`        | 90         |
| Virtual Network  | `vnet`       | `vnet-{project}-{env}`      | 64         |
| Subnet           | `snet`       | `snet-{purpose}-{env}`      | 80         |
| NSG              | `nsg`        | `nsg-{purpose}-{env}`       | 80         |
| Key Vault        | `kv`         | `kv-{short}-{env}-{suffix}` | **24**     |
| Storage Account  | `st`         | `st{short}{env}{suffix}`    | **24**     |
| App Service Plan | `asp`        | `asp-{project}-{env}`       | 40         |
| App Service      | `app`        | `app-{project}-{env}`       | 60         |
| SQL Server       | `sql`        | `sql-{project}-{env}`       | 63         |
| SQL Database     | `sqldb`      | `sqldb-{project}-{env}`     | 128        |
| Static Web App   | `stapp`      | `stapp-{project}-{env}`     | 40         |
| Log Analytics    | `log`        | `log-{project}-{env}`       | 63         |
| App Insights     | `appi`       | `appi-{project}-{env}`      | 255        |
| Container App    | `ca`         | `ca-{project}-{env}`        | 32         |
| Container Env    | `cae`        | `cae-{project}-{env}`       | 60         |
| Cosmos DB        | `cosmos`     | `cosmos-{project}-{env}`    | 44         |
| Service Bus      | `sb`         | `sb-{project}-{env}`        | 50         |

**Length-constrained resources** (Key Vault, Storage — 24 char limit):

```bicep
var kvName = 'kv-${take(projectName, 8)}-${take(environment, 3)}-${take(uniqueSuffix, 6)}'
var stName = 'st${take(replace(projectName, '-', ''), 8)}${take(environment, 3)}${take(uniqueSuffix, 6)}'
```

**Rules**: lowercase with hyphens, include `uniqueSuffix` in globally unique names,
use `take()` to truncate, no hyphens in Storage Account names.

### azure.yaml Naming Convention

Every `generated-scenarios/{project}/azure.yaml` MUST follow this naming pattern:

```yaml
name: tdd-azd-{project}
metadata:
  template: tddazd-{project}@1.0.0
infra:
  provider: bicep
  path: ./infra
```

| Field      | Pattern                  | Example (`newfoundrydemo`)    |
| ---------- | ------------------------ | ----------------------------- |
| `name`     | `tdd-azd-{project}`      | `tdd-azd-newfoundrydemo`      |
| `template` | `tddazd-{project}@1.0.0` | `tddazd-newfoundrydemo@1.0.0` |

> [!IMPORTANT]
> The `name` field uses `tdd-azd-` prefix (with hyphens).
> The `template` field uses `tddazd-` prefix (no hyphens before project name).
> This is mandatory for all scenarios — agents generating `azure.yaml` must apply this.

---

## 2. Azure Verified Modules (AVM)

### AVM-First Policy

1. Check AVM availability first via `mcp_bicep_list_avm_metadata` or the official AVM index.
1. Use a pinned applicable AVM only when its compiled resources, SKU and security satisfy policy.
1. If no applicable AVM exists, or a compiled AVM necessarily declares forbidden resources
   (including conditional declarations) or cannot meet stronger security requirements, record
   the module version and evidence. Use a direct declaration only for the already-permitted resource.
   Checker limitations and unbounded parameters do not justify bypassing validation.
1. Validate the actual complete compiled template against the central policy. This fallback never
   changes the allowlist, overrides security, or exempts conditional resources.

### Common AVM Modules

| Resource           | Module Path                                        | Min Version |
| ------------------ | -------------------------------------------------- | ----------- |
| Key Vault          | `br/public:avm/res/key-vault/vault`                | `0.11.0`    |
| Virtual Network    | `br/public:avm/res/network/virtual-network`        | `0.5.0`     |
| Storage Account    | `br/public:avm/res/storage/storage-account`        | `0.14.0`    |
| App Service Plan   | `br/public:avm/res/web/serverfarm`                 | `0.4.0`     |
| App Service        | `br/public:avm/res/web/site`                       | `0.12.0`    |
| SQL Server         | `br/public:avm/res/sql/server`                     | `0.10.0`    |
| Log Analytics      | `br/public:avm/res/operational-insights/workspace` | `0.9.0`     |
| App Insights       | `br/public:avm/res/insights/component`             | `0.4.0`     |
| NSG                | `br/public:avm/res/network/network-security-group` | `0.5.0`     |
| Static Web App     | `br/public:avm/res/web/static-site`                | `0.4.0`     |
| Container App      | `br/public:avm/res/app/container-app`              | `0.11.0`    |
| Container Env      | `br/public:avm/res/app/managed-environment`        | `0.8.0`     |
| Cosmos DB          | `br/public:avm/res/document-db/database-account`   | `0.10.0`    |
| Front Door         | `br/public:avm/res/cdn/profile`                    | `0.7.0`     |
| Service Bus        | `br/public:avm/res/service-bus/namespace`          | `0.10.0`    |
| Container Registry | `br/public:avm/res/container-registry/registry`    | `0.6.0`     |

### AVM Usage Pattern

```bicep
module keyVault 'br/public:avm/res/key-vault/vault:0.11.0' = {
  name: '${kvName}-deploy'
  params: {
    name: kvName
    location: location
    tags: tags
    enableRbacAuthorization: true
    enablePurgeProtection: true
  }
}
```

### AVM Known Pitfalls

| Module                 | Issue                                       | Fix                                          |
| ---------------------- | ------------------------------------------- | -------------------------------------------- |
| Log Analytics | Quota types vary by pinned module version | Version 0.16.1 uses `dailyQuotaGb: '5'` |
| Container Env          | API property names vary by pinned version    | Check the pinned module schema. |
| Container App          | `scaleSettings` is object, not array        | Check AVM schema for exact shape             |
| SQL Server             | `sku` is typed object `{name,tier,cap}`     | Pass full SKU object                         |
| App Service            | Instrumentation key deprecated              | Use `APPLICATIONINSIGHTS_CONNECTION_STRING`  |
| Key Vault              | `softDeleteRetentionInDays` is immutable    | Set correctly on first deploy (default: 90)  |
| Static Web App         | Free SKU unreliable via ARM in some regions | Use `Standard` for reliable Bicep deployment |
| Static Web Apps region | Only 5 regions available                    | Use `westeurope` for EU                      |

For AVM managed-environment 0.17 (API 2026-01-01), use `appLogsConfiguration`
with `destination: 'none'` when platform logs must not be persisted. Omit
`logAnalyticsConfiguration` to avoid the shared-key logging path.

---

## 3. Bicep Patterns

### Private Endpoint Wiring

Three-resource pattern: private endpoint → DNS zone group → DNS zone link.

```bicep
resource privateEndpoint 'Microsoft.Network/privateEndpoints@2024-01-01' = {
  name: 'pe-${serviceName}-${uniqueSuffix}'
  location: location
  tags: tags
  properties: {
    subnet: { id: subnetId }
    privateLinkServiceConnections: [
      {
        name: 'plsc-${serviceName}'
        properties: {
          privateLinkServiceId: targetResourceId
          groupIds: [groupId]
        }
      }
    ]
  }
}

resource privateDnsZoneGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2024-01-01' = {
  parent: privateEndpoint
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      {
        name: 'config'
        properties: { privateDnsZoneId: privateDnsZoneId }
      }
    ]
  }
}
```

**Group IDs by service type:**

| Service       | Group ID    | DNS Zone                             |
| ------------- | ----------- | ------------------------------------ |
| Storage Blob  | `blob`      | `privatelink.blob.core.windows.net`  |
| Storage Table | `table`     | `privatelink.table.core.windows.net` |
| Key Vault     | `vault`     | `privatelink.vaultcore.azure.net`    |
| SQL Server    | `sqlServer` | `privatelink.database.windows.net`   |
| Cosmos DB     | `Sql`       | `privatelink.documents.azure.com`    |
| App Service   | `sites`     | `privatelink.azurewebsites.net`      |
| Event Hub     | `namespace` | `privatelink.servicebus.windows.net` |
| Container Reg | `registry`  | `privatelink.azurecr.io`             |

### Diagnostic Settings

The central policy permits one explicit `Microsoft.Insights/diagnosticSettings` declaration per scenario
for a scenario-owned Container Apps managed environment, sending both enabled console/system log categories
to its same-group Log Analytics workspace with Dedicated tables and optional AllMetrics.
Use direct same-group `resourceId(type, name)` expressions for scope and destination and apply the
[complete diagnostic-settings bounds](
../hack-builder-workflow/references/allowed-azure-resources.md#container-apps-diagnostic-settings).
Configure the environment's log destination as `azure-monitor`; no shared keys or other destinations are permitted.
Other diagnostic settings remain denied. This policy allowance grants no deployment authority, and actual
resource ownership and ingestion must be verified after an authorized deployment.

### Conditional Deployment

```bicep
@description('Deploy a Redis cache for session state')
param deployRedis bool = false

module redis 'modules/redis.bicep' = if (deployRedis) {
  name: 'redis-cache'
  params: {
    name: 'redis-${projectName}-${environment}-${uniqueSuffix}'
    location: location
    tags: tags
  }
}

output redisHostName string = deployRedis ? redis.outputs.hostName : ''
```

### Module Composition Contract

Every module accepts `name`, `location`, `tags`, `logAnalyticsWorkspaceName`.
Every module outputs `resourceId`, `resourceName`, `principalId`.

```bicep
// modules/storage.bicep
@description('Storage account name (max 24 chars)')
param name string
@description('Azure region')
param location string
@description('Resource tags')
param tags object
@description('Log Analytics workspace name for diagnostics')
param logAnalyticsWorkspaceName string

// ... resource definition ...

@description('Resource ID of the storage account')
output resourceId string = storageAccount.id
@description('Name of the storage account')
output resourceName string = storageAccount.name
@description('Principal ID of the managed identity (empty if none)')
output principalId string = storageAccount.identity.?principalId ?? ''
```

### Managed Identity Binding

```bicep
resource roleAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(keyVault.id, appService.id, keyVaultSecretsUserRoleId)
  scope: keyVault
  properties: {
    roleDefinitionId: subscriptionResourceId(
      'Microsoft.Authorization/roleDefinitions',
      keyVaultSecretsUserRoleId
    )
    principalId: appService.identity.principalId
    principalType: 'ServicePrincipal'
  }
}
```

**Common role definition IDs:**

| Role                      | ID                                     |
| ------------------------- | -------------------------------------- |
| Key Vault Secrets User    | `4633458b-17de-408a-b874-0445c86b69e6` |
| Storage Blob Data Reader  | `2a2b9908-6ea1-4ae2-8e65-a410df84e7d1` |
| Storage Blob Data Contrib | `ba92f5b4-2d11-453d-a403-e96b0029c9fe` |
| Cosmos DB Account Reader  | `fbdf93bf-df7d-467e-a4d2-9458aa1360c8` |
| SQL DB Contributor        | `9b7fa17d-e63e-47b0-bb0a-15c516ac86ec` |

### Deployer Data Plane Access (MANDATORY)

Apply the workflow's [deployment-user access matrix](
../hack-builder-workflow/SKILL.md#deployment-user-full-scenario-access) and
the [allowed roles](../hack-builder-workflow/references/allowed-azure-resources.md#identity-data-and-operations).
Resolve the deployer's principal from the confirmed CLI context and require it;
do not silently omit assignments when it is missing. Provision only permitted,
least-privilege roles at the required scopes, separate from the workload identity.
If the allowed roles cannot satisfy the access matrix, report the conflict rather
than granting a broader role or weakening acceptance.

## 4. Architecture Diagrams

> [!CAUTION]
> **MANDATORY DELIVERABLES — Both diagram types are required for every scenario.**
> A scenario is NOT complete without both the architecture diagram AND the runtime flow diagram.

### Output Naming

```text
generated-scenarios/{project}/
├── 03-architect-diagram.py              # Architecture diagram source
├── 03-architect-diagram.png             # Architecture diagram PNG
├── 04-runtime-diagram.png              # Runtime flow diagram PNG
```

### Execution

The `az-04-diagrams` task generates both diagrams after architecture completion.
Follow the [delegation contract](../hack-builder-workflow/references/delegation-contract.md);
do not duplicate diagram generation in architecture/bicep tasks. Save and execute the sources:

```bash
python3 generated-scenarios/{project}/03-architect-diagram.py
python3 generated-scenarios/{project}/04-runtime-diagram.py
```

Verify both PNGs exist on disk before marking Step 3 complete.
Delete the temporary `04-runtime-diagram.py` after successful rendering.
The standalone Diagrammer may use other names for explicitly requested ad-hoc work.

### Diagram Types

| Type                     | Purpose                                             | File Prefix                    |
| ------------------------ | --------------------------------------------------- | ------------------------------ |
| **Architecture Diagram** | Static resource layout, boundaries, Azure hierarchy | `03-architect-diagram`         |
| **Runtime Flow Diagram** | Data paths, request flows, auth chains at runtime   | `04-runtime-diagram` |

### Runtime Flow Diagram Guidelines

The runtime diagram shows how data and requests move through the architecture during operation:

- **Request paths**: User → App Gateway/Front Door → App Service → Database
- **Data flows**: App → Storage (read/write), App → Cache (read), App → Event Hub (publish)
- **Auth flows**: App → Managed Identity → Key Vault, App → Entra ID
- **Telemetry flows**: App → App Insights → Log Analytics
- Use `Edge(label="...")` with flow taxonomy labels (request, read, write, auth, telemetry)
- Use `Edge(style="dashed")` for config/secret retrieval flows
- Use `direction="LR"` to emphasize the flow direction

### Diagram Contract

- Cluster vars: `clu_<scope>_<slug>` (scope: `sub|rg|net|tier|zone|ext`)
- Node vars: `n_<domain>_<service>_<role>` (domain: `edge|web|app|data|id|sec|ops|int`)
- Flow taxonomy: `auth|request|response|read|write|event|replicate|secret|telemetry|admin`
- Default `direction="LR"` unless justified
- Short labels (2-4 words), max 3 edge styles

### Prerequisites

Use the [repository prerequisite setup](../../../PREREQUISITES.md) before starting workers:
install root `requirements.txt` in the FBC Builder environment
(repository `.venv`, or `%LOCALAPPDATA%\FBCBuilder\.venv` for Windows OneDrive/SharePoint clones)
and native Graphviz with `dot` on the new server's PATH.
The checker performs an actual PNG render. A Python package alone does not install native Graphviz.
Missing shared tools require a user-coordinated setup decision, not another in-worker installer attempt.

### Quick Start

```python
from diagrams import Diagram, Cluster, Edge
from diagrams.azure.compute import AppServices
from diagrams.azure.database import CosmosDb
from diagrams.azure.network import ApplicationGateway
from diagrams.azure.security import KeyVaults
from diagrams.azure.identity import ActiveDirectory

graph_attr = {
    "bgcolor": "white",
    "pad": "0.8",
    "nodesep": "0.9",
    "ranksep": "0.9",
    "splines": "spline",
    "fontname": "Arial Bold",
    "fontsize": "16",
    "dpi": "150",
}

node_attr = {
    "fontname": "Arial Bold",
    "fontsize": "11",
    "labelloc": "t",
}

cluster_style = {"margin": "30", "fontname": "Arial Bold", "fontsize": "14"}

with Diagram("Architecture",
             show=False,
             direction="LR",
             graph_attr=graph_attr,
             node_attr=node_attr):

    with Cluster("Resource Group", graph_attr=cluster_style):
        app = AppServices("Web App")
        db = CosmosDb("Cosmos DB")

    app >> Edge(label="Managed Identity") >> db
```

### Azure Service Categories

| Category        | Import                       | Key Services                                           |
| --------------- | ---------------------------- | ------------------------------------------------------ |
| **Compute**     | `diagrams.azure.compute`     | VM, AKS, Functions, App Service, Container Apps        |
| **Networking**  | `diagrams.azure.network`     | VNet, Load Balancer, App Gateway, Front Door, Firewall |
| **Database**    | `diagrams.azure.database`    | SQL, Cosmos DB, PostgreSQL, MySQL, Redis               |
| **Storage**     | `diagrams.azure.storage`     | Blob, Files, Data Lake, Queue, Table                   |
| **Integration** | `diagrams.azure.integration` | Logic Apps, Service Bus, Event Grid, APIM              |
| **Security**    | `diagrams.azure.security`    | Key Vault, Sentinel, Defender                          |
| **Identity**    | `diagrams.azure.identity`    | Entra ID, Managed Identity                             |
| **Monitor**     | `diagrams.azure.monitor`     | Monitor, App Insights, Log Analytics                   |

### Connection Syntax

```python
a >> b                              # Simple arrow
a >> b >> c                         # Chain
a >> [b, c, d]                      # Fan-out
[a, b] >> c                         # Fan-in
a >> Edge(label="HTTPS") >> b       # Labeled
a >> Edge(style="dashed") >> b      # Dashed (config/secrets)
```

### Clusters

Map Azure hierarchy: Subscription -> Resource Group -> VNet -> Subnet.
Include CIDR blocks in VNet/Subnet labels.

```python
with Cluster("rg-app-prod"):
    with Cluster("vnet-spoke (10.1.0.0/16)"):
        with Cluster("snet-app (10.1.1.0/24)"):
            app = AppServices("Web App")
```

### Guardrails

- **DO**: Save to `generated-scenarios/{project}/` with `projectname-*` prefix
- **DO**: Execute Python to generate PNG, verify it exists
- **DO**: Use actual resource names from IaC, not placeholders
- **DO**: Use `labelloc='t'` in `node_attr` for clean labels
- **DON'T**: Skip PNG generation
- **DON'T**: Use invalid or made-up diagram node types
- **DON'T**: Use Mermaid for architecture diagrams (always Python `diagrams`)

---

## 5. Artifact Templates

### Generation Rules

| Rule                | Requirement                                             |
| ------------------- | ------------------------------------------------------- |
| **Template H2s**    | Use H2 text from this skill verbatim, in listed order   |
| **No omissions**    | Every listed H2 must appear in output                   |
| **Anchor rule**     | Extra sections allowed only AFTER last required H2      |
| **Attribution**     | Include: `> Generated by {agent} agent \| {YYYY-MM-DD}` |
| **Output folder**   | All artifacts to `generated-scenarios/{project}/`                  |
| **No placeholders** | No "TBD", "Insert here", or "TODO" in final output      |

### Project Scenario README

Every project in `generated-scenarios/{project}/` **MUST** have a `README.md`.
Template: `.github/skills/az-azure-artifacts/templates/PROJECT-README.template.md`

After saving step artifacts, update README: mark step complete, add artifact files,
update date and progress percentage (each step ≈ 14%).

### Documentation Styling

**Callout styles:**

```markdown
> [!NOTE] — Informational
> [!TIP] — Best practice
> [!IMPORTANT] — Critical configuration
> [!WARNING] — Security/reliability risk
> [!CAUTION] — Data loss / breaking change
```

Use plain headings, prose and navigation without decorative emoji. Write status
as words such as `complete`, `pending`, `warning` or `failed`, and name resource
categories in text. Preserve functional time/difficulty badges, Markdown
checkboxes, alert callouts and meaningful architecture/service images.

---

## 6. Demo Guide Patterns

> [!CAUTION]
> **MANDATORY — Playwright Screenshots Are Required**
>
> Every demo guide MUST include Playwright-captured screenshots of the deployed
> Azure resources. This is a required deliverable, not a nice-to-have.
> Screenshots MUST be stored in `generated-scenarios/{project}/demoguide/images/`.

### Screenshot Requirements

| Screenshot                               | Source                                   | Required  |
| ---------------------------------------- | ---------------------------------------- | --------- |
| Resource group overview                  | Azure Portal → Resource Group → Overview | Yes       |
| Key resource detail (per major resource) | Azure Portal → Resource → Overview       | Yes       |
| Network topology (if VNet present)       | Azure Portal → VNet → Diagram            | If VNet   |
| Demo step result (per step)              | Portal view showing expected outcome     | Yes       |
| Deployed webapp homepage (if webapp)     | Live webapp URL in browser               | If webapp |

### Screenshot Workflow

1. Use Playwright MCP `browser_take_screenshot` to capture each required screenshot
2. Store in `generated-scenarios/{project}/demoguide/images/` with descriptive filenames
3. Reference in demo guide using: `<img src="demoguide/images/{filename}.png" alt="{desc}" style="width:70%;" />`
4. If Playwright unavailable: insert `TODO: capture screenshot` placeholders **and report to user**

{context will be added later}

### Quality Standards

- Every CLI command uses actual project resource names (no `{placeholder}` in final output)
- Time estimates add up to ±2 min of audience format total
- Contingency playbook covers top 3 most likely failure scenarios
- Pre-demo checklist validates all resources the demo touches
- Talking points match the selected audience persona tone

---

## 7. Webapp Development Patterns

For full details, see `.github/skills/az-webapp-development/SKILL.md`.

### When to Generate a Sample Webapp

| Compute Target   | Webapp? | Host Type      |
| ---------------- | ------- | -------------- |
| App Service      | Yes     | `appservice`   |
| Container Apps   | Yes     | `containerapp` |
| ACI              | Yes     | `aci`          |
| AKS              | Yes     | `aks`          |
| Virtual Machines | No      | —              |

### Industry Data Models

| Industry      | Entities                       |
| ------------- | ------------------------------ |
| Healthcare    | Doctor, Patient, Appointment   |
| Retail        | Product, Category, Order       |
| Finance       | Customer, Account, Transaction |
| Education     | Student, Course, Enrollment    |
| Hospitality   | Room, Guest, Reservation       |
| Logistics     | Shipment, Warehouse, Driver    |
| Real Estate   | Property, Agent, Listing       |
| Manufacturing | Product, WorkOrder, Machine    |

### Data Strategy

The webapp's data storage depends on the architecture:

| Designated Workflow Backend     | Data Strategy              | Fallback   |
| ------------------------------- | -------------------------- | ---------- |
| Storage Account (Table Storage) | `Azure.Data.Tables` SDK    | —          |
| SQL Database                    | `Microsoft.Data.SqlClient` | —          |
| Cosmos DB                       | `Microsoft.Azure.Cosmos`   | —          |
| Redis Cache                     | Redis caching SDK          | —          |
| **No data service**             | —                          | Local JSON |

> Use the backend designated for the workflow; do not substitute local JSON for a required Azure
> backend or select a service merely because the architecture uses it for another purpose.

### azd Service Wiring

When a sample webapp is generated, `azure.yaml` gains a `services:` block:

```yaml
services:
  web:
    project: ./src/{ProjectName}.Web
    host: { appservice|containerapp|aci|aks }
    language: csharp
```

Container targets also require a `docker.path` entry pointing to the Dockerfile.
