---
description: ".NET C# coding standards, project structure, and sample data patterns for demo web applications"
applyTo: "**/*.cs,**/*.csproj,**/Dockerfile"
---

# .NET Web Application Instructions

## Framework Requirements

- **Target framework**: Default to supported, serviced `net10.0`. `net11.0` is permitted when the SDK, host,
  runtime image and selected packages support the scenario. Verify current support and explicitly select
  the target when scaffolding; keep the app, tests, images and deployment configuration consistent.
- **Project type**: ASP.NET Core Razor Pages (`dotnet new webapp`)
- **Scope**: Build the smallest complete proof of concept for the confirmed business workflow, not an
  enterprise platform. Preserve the security, data-boundary and acceptance requirements in the workflow.
- **Data strategy**: Use the Azure data backend designated for the workflow; use local JSON only when the
  architecture permits it. Do not select a service solely because it exists elsewhere in the architecture.

## Project Structure

This is a starting point, not a required entity or CRUD inventory:

```text
{ProjectName}.Web/
├── {ProjectName}.Web.csproj
├── Program.cs
├── appsettings.json
├── Models/           → Domain entity classes
├── Services/         → Workflow and selected data services
├── SeedData/         → Required, publishable sample files when applicable
├── Pages/            → Razor Pages for required workflows
└── wwwroot/          → Static assets (CSS, JS)
```

## Coding Standards

### General

- Use file-scoped namespaces
- Use primary constructors where appropriate
- Prefer `string.Empty` over `""`
- Initialize collection properties with `new()` or `[]`
- Use `required` or `= string.Empty` for non-nullable string properties

### Models

- Use identifiers and field types that preserve the supplied data and the business workflow
- Use C# records for immutable data if appropriate
- Keep models flat — no deep object graphs
- Include only entities needed for the confirmed scenario

### Services

- Register the designated data service with a lifetime appropriate to its dependencies
- Use `SampleDataService` only when the design permits local JSON data
- Use `System.Text.Json` for deserialization (not Newtonsoft)
- Use `Azure.Identity` (`DefaultAzureCredential`) for authenticating to Azure services
- Load seed data lazily on first access
- Report missing or malformed required files explicitly; do not turn missing data into a successful empty result

### Razor Pages

- One page model per `.cshtml.cs` file
- Use constructor injection for the services each page actually needs
- Keep page models thin — delegate to service
- Use tag helpers for forms and links

### Seed Data

- Use supplied synthetic records and documents; derive actions from the requirements' industry,
  optional `businessUnits`, personas and handoffs. Preserve supplied labels; Generic
  is exclusive and means a typical industry workflow without unit targeting.
- For catalog adaptations, adapt the target business app to the supplied data rather than
  relabeling source examples. Use source architecture as read-only guidance;
  never copy deployment state, secrets, scopes, approvals, packages or runtime success.
- Cover selected-unit workflows, cross-unit handoffs and negative cases in tests.
- Preserve supplied identity provenance and exact recorded identities across
  seeds, app displays, grounding, evaluations and learner/coach fixtures.
- Use supplied fixture formats and records; do not generate replacement datasets.
- Preserve supplied fixture formats and property names; map them to C# models as needed
- Include varied data (different statuses, dates, amounts)
- No real personal information — use fictional names and addresses

## .csproj Template

```xml
<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
  <ItemGroup>
    <Content Update="SeedData\**\*.json" CopyToOutputDirectory="PreserveNewest"
             CopyToPublishDirectory="PreserveNewest" />
  </ItemGroup>
</Project>
```

> [!IMPORTANT]
> The Web SDK includes JSON content by default. Update its metadata rather than duplicating
> an implicit item. Verify the actual build and publish output; never publish protected fixtures.
> Use `net11.0` above only when the target selection requirements are met.

## Dockerfile Requirements (Container Targets)

- Use multi-stage build: SDK image for build, ASP.NET image for runtime
- Pin the SDK build stage to `--platform=$BUILDPLATFORM` to avoid emulated SDK crashes on ARM64 hosts.
  Retain the intended target platform for the runtime stage. Portable framework-dependent IL with
  `UseAppHost=false` does not require a target-architecture SDK. For RID-specific/native output,
  align restore/publish runtime arguments and lock files explicitly; preserve locked restore.
  Diagnose generated Dockerfile platform selection before requesting shared Docker/emulator repair.
- Match SDK and ASP.NET runtime base-image versions to the selected supported .NET target
- Expose port 8080 (ASP.NET Core default in containers)
- Set `ASPNETCORE_URLS=http://+:8080`
- Use `/p:UseAppHost=false` in publish for smaller images

## appsettings.json Template

```json
{
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft.AspNetCore": "Warning"
    }
  },
  "AllowedHosts": "*"
}
```

## Anti-Patterns to Avoid

- ❌ Do not use Entity Framework or any ORM — use native SDKs (`Azure.Data.Tables`, `Microsoft.Azure.Cosmos`, `Microsoft.Data.SqlClient`)
- ❌ Do not substitute local JSON for the Azure backend required by the workflow
- ❌ Do not use consent-dependent Entra sign-in, anonymous bypasses or hard-coded shared demo passwords
- ❌ Do not add external calls or Swagger/OpenAPI without a confirmed scenario need
- ❌ Do not use `IConfiguration` for seed data paths — use `IWebHostEnvironment.ContentRootPath`
- ❌ Do not add health check endpoints unless the selected hosting or scenario requires them
- ❌ Do not store secrets in appsettings.json — use environment variables or managed identity

## Sample authentication and Azure access

Apply the [local-account and Azure RBAC contract](
../skills/hack-builder-workflow/SKILL.md#sample-application-accounts-and-azure-resource-access).
Sample apps authenticate local app accounts with salted framework password hashes, secure cookies,
CSRF checks, bounded sessions and login lockout/throttling. Enforce server-assigned roles.
Never use Entra ID authentication if admin consent is required.
Record generated participant and coach credentials separately in private, gitignored deployment access files;
public guides contain placeholders and delivery instructions, not live passwords.
Azure runtime calls always use managed identity. Provision the reviewed least-privilege Azure control/data-plane
roles for the deploying admin user too; operator CLI validation does not replace app managed-identity tests.
