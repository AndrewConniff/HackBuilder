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
  architecture permits it. Public synthetic fixtures/service doubles can isolate local tests without replacing
  the hosted backend. Do not select a service solely because it exists elsewhere in the architecture.

## Reusable app and bounded validation

Use the [reusable .NET app](../../reusable%20templates/dotnet-hack-app/README.md) when its target and login
contract fit. Apply the application skill's
[template adaptation and quality-check contract](
../skills/az-webapp-development/SKILL.md#template-adaptation-and-quality-check-contract).
Adapt HTML/Razor, text, images/alt text, JavaScript and CSS to the supplied data, units and workflow;
do not ship the template's generic table as a completed scenario.
Pictures come only from the industry library through marked slots; see
[industry imagery](../skills/az-webapp-development/SKILL.md#industry-imagery). Every page with a heading keeps one.
Follow that contract's plain-language writing guidance and add accessible tooltips explaining features and
unfamiliar controls or data. Keep essential instructions and errors visible rather than tooltip-only.
Read JSON using `System.Text.Json` and display only role-authorized records;
never serve protected data as static assets.

Apply the [reusable support and creation contract](
../skills/hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract).
Assess source/configuration, authentication/roles, JSON/CSV ingestion/display, errors and publish inventory once.
Do not impose local mocked/unit/integration/client/UI scenario-test gates or mandatory local SDK/Docker/Checkov.
Build once on the authorized cloud path or reuse a reviewed unchanged image; verify after deployment.
Do not recreate Azure privacy with emulators, encryption frameworks, credential journals or custom scanners.
Azure privacy/access verification belongs to authorized post-deployment checks and stays visibly deferred locally;
do not claim it passed or remove static infrastructure/resource-policy validation.
Private Blob containers and managed-identity RBAC are the default storage pattern; Key Vault is only for required
secrets, not a replacement for managed identity.
Explicit stronger network requirements still need policy reconciliation.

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

- Apply the [builder-owned data-pack contract](../skills/hack-builder-workflow/SKILL.md#builder-owned-data-packs).
  "Supplied data pack" means FBC Builder supplies it; author missing synthetic records, mappings, history,
  held-back/protected cases, independent scoring keys and loaders in application-owned paths.
  Label generated provenance, use actual release hashes and keep protected keys out of public/publish assets.
- Use actual imported synthetic records and documents; derive actions from the requirements' industry,
  optional `businessUnits`, personas and handoffs. Preserve supplied labels; Generic
  is exclusive and means a typical industry workflow without unit targeting.
- For catalog adaptations, adapt the target business app to the supplied data rather than
  relabeling source examples. Use source architecture as read-only guidance;
  never copy deployment state, secrets, scopes, approvals, packages or runtime success.
- Preserve selected-unit workflows, cross-unit handoffs and negative cases for actual deployed acceptance.
- Preserve supplied identity provenance and exact recorded identities across
  seeds, app displays, grounding, evaluations and learner/coach fixtures.
- Preserve actual imported fixture formats and records; do not overwrite them with generated replacements.
  A brief's reference to a pack with no files is an authoring assignment, not a missing user-upload prerequisite.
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

For business apps, reuse the [Fluent-based application foundation][fluent-app] when its contract fits:
cards, official icons, navigation, record filtering/details and the connected real-agent action.
Follow the [visual/industry-image guidance][visual-guidance] for scenario-time licensed web imagery,
local optimized assets, attribution and clear accessible help. Do not require another UI framework or
runtime CDN. Frontend build dependencies belong on the selected build host.

[fluent-app]: ../../reusable%20templates/dotnet-hack-app/README.md
[visual-guidance]: ../skills/az-webapp-development/SKILL.md#8-visual-theme-and-fluent-design

Apply the [local-account and Azure RBAC contract](
../skills/hack-builder-workflow/SKILL.md#sample-application-accounts-and-azure-resource-access).
Sample apps authenticate local app accounts with salted framework password hashes, secure cookies,
CSRF checks, bounded sessions and login lockout/throttling. Enforce server-assigned roles.
Never use Entra ID authentication if admin consent is required.
Record generated participant and coach credentials separately in private, gitignored deployment access files;
public guides contain placeholders and delivery instructions, not live passwords.
For demo app sign-in, generate eight-character random passwords and put the actual username/password and
application URL in the role's readable private access instructions. Supply those instructions to its users.
Keep the coach login separate for facilitator-only features, not as another Azure/Microsoft identity.
Azure runtime calls always use managed identity. Provision the reviewed least-privilege Azure control/data-plane
roles for the deploying admin user too; operator CLI validation does not replace app managed-identity tests.
