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
| **Data Storage** | `{approved workflow backend}`      |
| **Auth**         | Local accounts and server-assigned roles; Azure managed identity |

Describe the smallest complete business workflow and its required app components. Do not copy
example entities or pages that the confirmed scope does not need.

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

| Check                   | Status        |
| ----------------------- | ------------- |
| `dotnet build`          | Passed / Failed |
| Seed data files present | Passed / Failed |
| Dockerfile present      | Passed / Failed / N/A |
| azure.yaml wired        | Passed / Failed |
| Unit/persona workflow and data coverage | Passed / Failed |

Record the selected SDK/runtime and package versions, exact restore/build/test commands,
test counts, requirement coverage, missing fixtures and remaining gaps. Identify local doubles
and keep live managed-identity, Foundry and deployed workflow checks pending until actually verified.
