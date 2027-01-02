# Step 4b: Web Application Summary - {project-name}

Web Application Summary Contents

- [Application Overview](#application-overview)
- [Business Industry Context](#business-industry-context)
- [Data Model](#data-model)
- [Pages and Endpoints](#pages-and-endpoints)
- [Deployment Target](#deployment-target)
- [Build Validation](#build-validation)

## Application Overview

| Property         | Value                              |
| ---------------- | ---------------------------------- |
| **App Name**     | `{ProjectName}.Web`                |
| **Framework**    | `{selected supported .NET target}` (ASP.NET Core Razor Pages) |
| **Language**     | C#                                 |
| **Source Path**  | `src/{ProjectName}.Web/`           |
| **Data Storage** | `{JSON/CSV/tabular files in private Azure Blob containers}` |
| **Auth**         | Local accounts and server-assigned roles; Azure managed identity |

Describe the smallest complete business workflow and its required app components. Do not copy
example entities or pages that the confirmed scope does not need.
Reuse the canonical data viewer, identity and monitoring support; describe only necessary
scenario-specific changes. Keep any incompatible storage or application requirement explicit.

## Business Industry Context

| Property        | Value              |
| --------------- | ------------------ |
| **Industry**    | `{industry}`       |
| **Description** | `{brief-scenario}` |
| **Business Units** | `{supplied businessUnits, or unspecified}` |
| **Personas and Handoffs** | `{roles and relevant interactions}` |

Derive app actions, entities and seed relationships from this scope. Generic
means a typical industry workflow without unit targeting. For catalog adaptations,
adapt the business app to the target's supplied data rather than relabeling source examples.

## Data Model

### Entity: `{Entity1}`

| Field      | Type     | Description        |
| ---------- | -------- | ------------------ |
| `Id`       | `{type}` | Primary identifier |
| `{Field1}` | `{Type}` | `{description}`    |

**Input and provenance**: `{supplied or additional synthetic data and location}`

### Entity: `{Entity2}`

| Field      | Type     | Description        |
| ---------- | -------- | ------------------ |
| `Id`       | `{type}` | Primary identifier |
| `{Field1}` | `{Type}` | `{description}`    |

**Input and provenance**: `{supplied or additional synthetic data and location}`

## Pages and Endpoints

| Page               | Route     | Description                             |
| ------------------ | --------- | --------------------------------------- |
| `{page or action}` | `{route}` | `{business purpose and required role}` |

## Deployment Target

| Property             | Value                                        |
| -------------------- | -------------------------------------------- |
| **Compute Target**   | `{approved policy-compliant host}`           |
| **Dockerfile**       | `{Yes / No}`                                 |
| **azd Service Name** | `web`                                        |
| **azd Host**         | `{approved azd host}`                        |

### azure.yaml Service Configuration

```yaml
services:
  web:
    project: ./src/{ProjectName}.Web
    host: { host }
    language: csharp
```

## Build Validation

| Item | Status and evidence |
| ---- | ------------------- |
| Baseline provenance and scenario changes | {source/version and changed components} |
| Source/data/configuration creation review | {reviewed evidence or explicit gap} |
| Application image | {pending cloud build, actual successful cloud build, or reused immutable image evidence} |
| Deployed viewer, identity, data and telemetry | {pending until deployment, then actual observations} |
| Deployed Foundry workflow and negative case | {pending until deployment, then actual observations} |

Record the selected SDK/runtime and package versions without requiring a local SDK, Docker engine,
application build or mocked scenario tests. Prepare the real cloud build or reuse an approved immutable
image; capture its actual result before rolling out the viewer. Consume Storage, monitoring and Foundry
outputs as ordinary nonsecret configuration; keep genuine keys in Key Vault and prefer managed identity.
Do not treat source review or a successful image build as proof of deployed paths, effective access,
agent invocation or business outcomes. Record those observations only after deployment.
