---
name: az-webapp-development
description: >
    .NET 10 C# sample web application scaffolding, industry/business-unit seed data,
    Dockerfile generation, and azd service wiring for demo workload scenarios.
compatibility: Works with Claude Code, GitHub Copilot, VS Code, and any Agent Skills compatible tool.
license: MIT
metadata:
  author: petender
  version: "1.0"
  category: webapp-development
---

# Webapp Development Skill

Patterns and templates for scaffolding .NET 10 C# sample web applications
with industry-specific data for Azure demo scenarios. When the architecture
includes a data service (Storage Table, SQL, Cosmos DB, etc.), the app uses
that service as its data backend. Otherwise, it falls back to local JSON seed
files. Covers project structure, data service patterns, container support, and
azd integration.

The scenario orchestrator performs application development directly in its own
context. Read the [companion application reference](./app-creation-SKILL.md)
for real Foundry invocation and
[preserved development patterns](./references/historical-development.md) as
needed. Historical role declarations, tool lists and handoffs are inactive;
never invoke a development agent. Follow the
[workflow contract](../hack-builder-workflow/SKILL.md), and keep local-only
portal preparation separate from authorized Azure deployment.

Complete and report architecture and both design diagrams before creating or changing the application.
Inspect existing application code read-only where needed; reconcile material design changes before implementing them.

## Business scope prerequisite

Read the approved design's industry, optional `businessUnits`, personas and workflows from
requirements. Preserve supplied labels and apply the workflow's Generic exclusivity. Generic
uses a typical industry workflow without unit targeting; specific selections
shape the app's pages, actions, role labels, ownership and cross-unit handoffs.
When units are unspecified, derive those details from the brief and data instead.

Use the imported synthetic data, documents and seed relationships for that scope.
Do not regenerate supplied data. Derive only missing application behavior and tests.
For example, retail plus `["finance", "operations"]` can center on store variance
review and operational remediation; retail plus `["generic"]` remains a typical
retail workflow without department targeting. Unit selection does not grant access:
preserve designed identity/RBAC and data boundaries.

For a catalog adaptation, use source architecture as read-only guidance and
adapt the business application to the target industry, business scope and imported data.
Do not merely rename source pages or copy source datasets/packages. Keep the source
untouched; never import deployment state, secrets, scopes, approvals or runtime success.
Refresh technical evidence and validate the new target independently.

Test representative records and actions for every selected unit, meaningful
cross-unit handoffs and negative access/error cases. Preserve the same scope in
demo prompts and later learner/coach fixtures. Keep catalog metadata current via
the workflow's `scripts\scenario_catalog.py refresh --metadata` procedure.

## Agentic workflow implementation

Implement the confirmed [pattern contract](../az-scenario-requirements/references/agentic-patterns.md)
from requirements/architecture rather than a fixed chatbot/specialist roster.
Wire actual Foundry invocation, typed handoffs/state, scoped tools, deterministic policies,
budget/termination rules, human gates and explicit recovery into the business app.
Expose the useful result and inspectable execution status without revealing hidden chain-of-thought.
Test selected coordination behavior, missing evidence, unauthorized actions and one pattern-specific failure.
Local fixtures may be synthetic; live agent responses and tool-action receipts must not be fabricated.

## Local application completion

Before reporting the application stage completed, map the actual brief's required workflows and data boundaries
to executable local tests and run them. Exercise the primary user action through the application boundary,
including representative supplied-data ingestion and its expected result when data was supplied. Test
participant/coach authorization and negative cases such as invalid input, missing required data or configuration,
and unavailable dependencies.
Exercise each selected unit and material handoff. A build, homepage response or isolated helper test does not
establish that these workflows work.

Record the exact test commands, results, covered requirements and remaining gaps in the application summary.
Create scenario-owned executable integration tests for these paths and run them through the actual application
boundary, not only helper classes. After the scenario's required restore/build, run
`python scripts\verify_dotnet_tests.py <scenario-test-project>` from the repository root for each
test project containing required behavior.
It runs `dotnet test --no-restore` and rejects failed runs and runs without test results or passing tests.
Record the exact command, counts, results and requirements covered. It cannot determine whether tests
meaningfully cover those requirements; inspect the tests and results. Zero tests, a failed command or
missing required path is incomplete. Exercise supplied-data loading,
authentication and wrong-role denial, the primary workflow and durable review/history when required by the
brief; use an explicit failing dependency case. Verify that Foundry invocation is wired through the app.
If a required local path is missing or fails, fix it or report the application stage as incomplete; do not
advance its completion merely because deployment can start. Test doubles may isolate external services locally,
but identify them and never present them as live Foundry, managed-identity or Azure acceptance. Verify those
separately after authorized deployment. Check compiled RBAC role assignments and data scopes against the
architecture; a resource-policy pass alone does not establish least privilege or fixture isolation.
Review monitoring dependencies with `az-scenario-bicep`: Application Insights may create alert resources outside
the compiled template. An unlisted provider-created resource is a policy blocker, not evidence that monitoring
should be disabled or a reason to bypass policy.

## Company branding prerequisite

Imported fictional company identities take precedence for imported data and branding.
Use the catalog procedure below only for additional identities absent from the intake.

Follow the [company identity rules](../az-consolidated/SKILL.md#fictitious-company-identity---csv-only).
Read the recorded company identity in `01-requirements.md` and preserve its intake
provenance. For a new identity absent from the intake, select and record a valid catalog entry.
Use its exact company name in page titles, navigation, chatbot instructions,
and company-bearing seed data; use the recorded slug for company-derived
technical identifiers. Prompt-derived themes may control styling, not invent
or override the company identity. Validate the same identity in both coach
and participant apps; never use a hard-coded sample company as a fallback.

## People dataset prerequisite

Preserve supplied synthetic people and their relationships. Apply the catalog procedure
below only to additional identities absent from the intake.

Follow the [people identity rules](../az-consolidated/SKILL.md#fictitious-people-identity---csv-only).
Read the repository-root `fictitious_people_names.csv` before creating additional customer,
employee, patient, doctor, guest, contact, or other person-bearing records.
Use exact `FullName` values, or the corresponding name fields from the same
record, with a deterministic entity-to-record mapping shared by every dataset,
loader, package, and UI example. Preserve Unicode and catalog name order.
Do not use Faker, invented names, cross-record first/last-name combinations,
or hard-coded examples as a fallback. Keep professional titles in separate fields.
The healthcare excerpt below illustrates schema only; verify its people against
the current catalog before use, just as for every other industry.

---

## 1. Project Structure

### Sample authentication and resource access

Apply [sample application accounts and Azure resource access](
../hack-builder-workflow/SKILL.md#sample-application-accounts-and-azure-resource-access).
Use local app accounts for sample sign-in; never use Entra ID authentication if admin consent is required.
Use the framework's password hashing and cookie authentication, durable role/account records,
CSRF protection, login lockout/throttling and persistent session keys. Keep participants out of coach roles.
Generate separate private participant and coach credential guides/access files; do not commit live passwords
or publish them with application assets or public guides.
All Azure resource calls use managed identity. Include scoped data-plane RBAC for the signed-in deploying
admin user as well as the workload identity, so initialization and full acceptance are actually executable.
This section overrides historical anonymous-demo guidance in this skill and its references.

Every sample webapp follows this layout:

```text
generated-scenarios/{project}/src/{ProjectName}.Web/
├── {ProjectName}.Web.csproj
├── Program.cs
├── appsettings.json
├── appsettings.Development.json
├── Dockerfile                    # Container targets only
├── .dockerignore                 # Container targets only
├── Models/
│   ├── {Entity1}.cs
│   ├── {Entity2}.cs
│   └── {Entity3}.cs
├── Services/
│   └── SampleDataService.cs
├── SeedData/
│   ├── {entity1}s.json
│   ├── {entity2}s.json
│   └── {entity3}s.json
├── Pages/
│   ├── Index.cshtml
│   ├── Index.cshtml.cs
│   ├── {Entity1}/
│   │   ├── Index.cshtml
│   │   ├── Index.cshtml.cs
│   │   ├── Details.cshtml
│   │   └── Details.cshtml.cs
│   ├── {Entity2}/
│   │   └── ... (same pattern)
│   └── Shared/
│       ├── _Layout.cshtml
│       └── _ViewImports.cshtml
└── wwwroot/
    ├── css/
    │   └── site.css
    └── lib/
```

### Naming Conventions

| Element        | Convention                  | Example              |
| -------------- | --------------------------- | -------------------- |
| Project folder | `{PascalCase}.Web`          | `HealthcareDemo.Web` |
| Model classes  | PascalCase singular         | `Patient`, `Doctor`  |
| Seed files     | camelCase plural `.json`    | `patients.json`      |
| Pages folders  | PascalCase plural of entity | `Pages/Patients/`    |
| Service class  | See data strategy below     | Depends on backend   |

### Data Strategy Decision

| Architecture Includes           | Service Class             | NuGet Packages Required                           |
| ------------------------------- | ------------------------- | ------------------------------------------------- |
| Storage Account (Table Storage) | `TableStorageDataService` | `Azure.Data.Tables`, `Azure.Identity`             |
| SQL Database                    | `SqlDataService`          | `Microsoft.Data.SqlClient`                        |
| Cosmos DB (NoSQL)               | `CosmosDataService`       | `Microsoft.Azure.Cosmos`                          |
| Cosmos DB (Table API)           | `TableStorageDataService` | `Azure.Data.Tables`, `Azure.Identity`             |
| Redis Cache                     | `RedisDataService`        | `Microsoft.Extensions.Caching.StackExchangeRedis` |
| **None of the above**           | `SampleDataService`       | (none — local JSON fallback)                      |

> **Rule**: Use the Azure data service when one is present in the architecture.
> Only fall back to `SampleDataService` with local JSON when no data endpoint exists.

---

## 2. Industry Data Templates

### Healthcare

**Models:**

```csharp
public class Doctor
{
    public int Id { get; set; }
    public string Name { get; set; } = string.Empty;
    public string Specialty { get; set; } = string.Empty;
    public string Email { get; set; } = string.Empty;
    public string Phone { get; set; } = string.Empty;
}

public class Patient
{
    public int Id { get; set; }
    public string Name { get; set; } = string.Empty;
    public DateTime DateOfBirth { get; set; }
    public string BloodType { get; set; } = string.Empty;
    public int DoctorId { get; set; }
}

public class Appointment
{
    public int Id { get; set; }
    public int PatientId { get; set; }
    public int DoctorId { get; set; }
    public DateTime ScheduledAt { get; set; }
    public string Reason { get; set; } = string.Empty;
    public string Status { get; set; } = "Scheduled";
}
```

**Seed data** (`doctors.json` excerpt):

```json
[
  {
    "Id": 1,
    "Name": "Airi Ilves",
    "Specialty": "Cardiology",
    "Email": "airi.ilves@clinic.local",
    "Phone": "555-0101"
  },
  {
    "Id": 2,
    "Name": "Hasan Ibrahimov",
    "Specialty": "Neurology",
    "Email": "hasan.ibrahimov@clinic.local",
    "Phone": "555-0102"
  }
]
```

### Retail

**Models:** `Product`, `Category`, `Order`

```csharp
public class Product
{
    public int Id { get; set; }
    public string Name { get; set; } = string.Empty;
    public string Description { get; set; } = string.Empty;
    public decimal Price { get; set; }
    public int CategoryId { get; set; }
    public int StockQuantity { get; set; }
}

public class Category
{
    public int Id { get; set; }
    public string Name { get; set; } = string.Empty;
    public string Description { get; set; } = string.Empty;
}

public class Order
{
    public int Id { get; set; }
    public string CustomerName { get; set; } = string.Empty;
    public DateTime OrderDate { get; set; }
    public decimal TotalAmount { get; set; }
    public string Status { get; set; } = "Pending";
    public List<int> ProductIds { get; set; } = new();
}
```

### Finance

**Models:** `Account`, `Transaction`, `Customer`

```csharp
public class Customer
{
    public int Id { get; set; }
    public string Name { get; set; } = string.Empty;
    public string Email { get; set; } = string.Empty;
    public DateTime MemberSince { get; set; }
}

public class Account
{
    public int Id { get; set; }
    public int CustomerId { get; set; }
    public string AccountType { get; set; } = "Checking";
    public decimal Balance { get; set; }
    public string Currency { get; set; } = "USD";
}

public class Transaction
{
    public int Id { get; set; }
    public int AccountId { get; set; }
    public DateTime Date { get; set; }
    public decimal Amount { get; set; }
    public string Type { get; set; } = string.Empty;
    public string Description { get; set; } = string.Empty;
}
```

### Education

**Models:** `Student`, `Course`, `Enrollment`

### Hospitality

**Models:** `Room`, `Guest`, `Reservation`

### Logistics

**Models:** `Shipment`, `Warehouse`, `Driver`

### Real Estate

**Models:** `Property`, `Agent`, `Listing`

### Manufacturing

**Models:** `Product`, `WorkOrder`, `Machine`

> For industries not listed: derive 2-4 entities from the project description,
> following the same patterns (Id, Name, descriptive fields, status fields).

---

## 3. Data Service Pattern

The `SampleDataService` loads JSON seed data at startup and serves it in-memory.

```csharp
using System.Text.Json;

public class SampleDataService
{
    private readonly IWebHostEnvironment _env;

    public SampleDataService(IWebHostEnvironment env)
    {
        _env = env;
    }

    public List<T> Load<T>(string fileName)
    {
        var path = Path.Combine(_env.ContentRootPath, "SeedData", fileName);
        if (!File.Exists(path))
            throw new FileNotFoundException("Required seed data not found.", path);

        var json = File.ReadAllText(path);
        return JsonSerializer.Deserialize<List<T>>(json, new JsonSerializerOptions
        {
            PropertyNameCaseInsensitive = true
        }) ?? throw new InvalidDataException($"Required seed data is null: {fileName}");
    }
}
```

**Registration in `Program.cs`:**

```csharp
builder.Services.AddSingleton<SampleDataService>();
```

---

## 3b. Azure Data Backend Patterns

When the architecture includes a data service, use the patterns below instead of
`SampleDataService`. The app should still include `SeedData/` JSON files — these
are used to **seed the backend on first run** if the data store is empty.

### Azure Table Storage (`Azure.Data.Tables`)

```csharp
using Azure.Data.Tables;
using Azure.Identity;
using System.Text.Json;

public class TableStorageDataService
{
    private readonly TableServiceClient _serviceClient;
    private readonly IWebHostEnvironment _env;

    public TableStorageDataService(TableServiceClient serviceClient, IWebHostEnvironment env)
    {
        _serviceClient = serviceClient;
        _env = env;
    }

    public async Task<List<T>> GetAllAsync<T>(string tableName)
        where T : class, ITableEntity, new()
    {
        var tableClient = _serviceClient.GetTableClient(tableName);
        await tableClient.CreateIfNotExistsAsync();
        var entities = new List<T>();
        await foreach (var entity in tableClient.QueryAsync<T>())
        {
            entities.Add(entity);
        }
        return entities;
    }

    public async Task<T?> GetByIdAsync<T>(
        string tableName,
        string partitionKey,
        string rowKey) where T : class, ITableEntity, new()
    {
        var tableClient = _serviceClient.GetTableClient(tableName);
        try
        {
            var response = await tableClient.GetEntityAsync<T>(partitionKey, rowKey);
            return response.Value;
        }
        catch (Azure.RequestFailedException ex) when (ex.Status == 404)
        {
            return null;
        }
    }

    public async Task SeedIfEmptyAsync<T>(string tableName, string seedFileName)
        where T : class, ITableEntity, new()
    {
        var tableClient = _serviceClient.GetTableClient(tableName);
        await tableClient.CreateIfNotExistsAsync();

        await foreach (var _ in tableClient.QueryAsync<T>(maxPerPage: 1))
        {
            return; // Table already has data
        }

        var path = Path.Combine(_env.ContentRootPath, "SeedData", seedFileName);
        if (!File.Exists(path))
            throw new FileNotFoundException("Required seed data not found.", path);

        var json = await File.ReadAllTextAsync(path);
        var options = new JsonSerializerOptions { PropertyNameCaseInsensitive = true };
        var items = JsonSerializer.Deserialize<List<T>>(json, options)
            ?? throw new InvalidDataException($"Required seed data is null: {seedFileName}");

        foreach (var item in items)
        {
            await tableClient.UpsertEntityAsync(item);
        }
    }
}
```

**Registration in `Program.cs` (Table Storage):**

```csharp
var storageEndpoint = builder.Configuration["StorageAccountEndpoint"]
    ?? builder.Configuration["AZURE_STORAGE_ENDPOINT"]
    ?? throw new InvalidOperationException("Storage account endpoint not configured");

builder.Services.AddSingleton(new TableServiceClient(new Uri(storageEndpoint), new DefaultAzureCredential()));
builder.Services.AddSingleton<TableStorageDataService>();
```

**Model adaptation for Table Storage entities:**

Models must implement `ITableEntity`. Use `PartitionKey` + `RowKey` as the key:

```csharp
using Azure;
using Azure.Data.Tables;

public class ProductEntity : ITableEntity
{
    public string PartitionKey { get; set; } = "Products";
    public string RowKey { get; set; } = string.Empty; // Use Id.ToString()
    public DateTimeOffset? Timestamp { get; set; }
    public ETag ETag { get; set; }

    public string Name { get; set; } = string.Empty;
    public string SKU { get; set; } = string.Empty;
    public string Category { get; set; } = string.Empty;
    public double UnitPrice { get; set; }
    public int StockQuantity { get; set; }
    public string Status { get; set; } = string.Empty;
}
```

### Azure SQL (`Microsoft.Data.SqlClient`)

```csharp
using Microsoft.Data.SqlClient;

public class SqlDataService
{
    private readonly string _connectionString;

    public SqlDataService(IConfiguration config)
    {
        _connectionString = config.GetConnectionString("SqlDb")
            ?? throw new InvalidOperationException("SQL connection string not configured");
    }

    public async Task<List<T>> QueryAsync<T>(string query, Func<SqlDataReader, T> map)
    {
        var results = new List<T>();
        await using var conn = new SqlConnection(_connectionString);
        await conn.OpenAsync();
        await using var cmd = new SqlCommand(query, conn);
        await using var reader = await cmd.ExecuteReaderAsync();
        while (await reader.ReadAsync())
        {
            results.Add(map(reader));
        }
        return results;
    }
}
```

### Cosmos DB (`Microsoft.Azure.Cosmos`)

```csharp
using Microsoft.Azure.Cosmos;

public class CosmosDataService
{
    private readonly CosmosClient _client;
    private readonly string _databaseName;

    public CosmosDataService(CosmosClient client, IConfiguration config)
    {
        _client = client;
        _databaseName = config["CosmosDbName"] ?? "DemoDB";
    }

    public async Task<List<T>> GetAllAsync<T>(string containerName)
    {
        var container = _client.GetContainer(_databaseName, containerName);
        var query = container.GetItemQueryIterator<T>();
        var results = new List<T>();
        while (query.HasMoreResults)
        {
            var response = await query.ReadNextAsync();
            results.AddRange(response);
        }
        return results;
    }
}
```

### Connection Configuration via App Settings

The Bicep templates should output connection strings or endpoints as app settings.
The webapp reads them from `IConfiguration`:

```json
{
  "StorageAccountEndpoint": "https://{storageAccountName}.table.core.windows.net",
  "ConnectionStrings": {
    "SqlDb": "Server={server}.database.windows.net;Database={db};Authentication=Active Directory Default;"
  },
  "CosmosDbEndpoint": "https://{accountName}.documents.azure.com:443/",
  "CosmosDbName": "DemoDB"
}
```

> At runtime, `azd` populates these values from Bicep outputs via environment variables.

---

## 4. Program.cs Template

```csharp
var builder = WebApplication.CreateBuilder(args);

builder.Services.AddRazorPages();
builder.Services.AddSingleton<SampleDataService>();

var app = builder.Build();

if (!app.Environment.IsDevelopment())
{
    app.UseExceptionHandler("/Error");
}

app.UseStaticFiles();
app.UseRouting();
app.MapRazorPages();

app.Run();
```

---

## 5. Dockerfile Pattern (Container Targets)

Multi-stage build for minimal image size:

```dockerfile
FROM --platform=$BUILDPLATFORM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src
COPY *.csproj .
RUN dotnet restore
COPY . .
RUN dotnet publish -c Release -o /app/publish /p:UseAppHost=false

FROM mcr.microsoft.com/dotnet/aspnet:10.0 AS runtime
WORKDIR /app
COPY --from=build /app/publish .
EXPOSE 8080
ENV ASPNETCORE_URLS=http://+:8080
ENTRYPOINT ["dotnet", "{ProjectName}.Web.dll"]
```

Run the SDK stage on Docker's `BUILDPLATFORM`, not the target runtime architecture.
On ARM64 development hosts, emulating the amd64 SDK can crash during restore or compilation;
an available Docker engine alone does not verify that path. Keep the runtime stage on the requested
`--platform` (for example `linux/amd64`); native SDK compilation does not change the deployed architecture
or switch to a remote build. Framework-dependent portable IL with `UseAppHost=false` can retain its
architecture-neutral restore/publish. For RID-specific dependencies, app hosts, ReadyToRun or native output,
use consistent `TARGETARCH`/runtime arguments for restore and publish and regenerate/revalidate lock files
deliberately; never drop `--locked-mode` just to pass.
Do not run target-architecture SDK probes as a universal prerequisite for this native-build pattern.
Verify the actual locked restore/publish, inspect the final runtime architecture and run the owned runtime
container. Do not repair shared Docker/QEMU configuration or ask users to change engines before diagnosing
the Dockerfile's build-platform selection.
An image that starts .NET but rejects missing required application settings has a configuration failure,
not a missing Docker/SDK prerequisite. Supply the scenario's explicit local test configuration or retain
that negative result; never relax production startup validation or claim agent/runtime success from it.
See [Microsoft multi-platform container guidance](https://learn.microsoft.com/en-us/dotnet/core/whats-new/dotnet-8/containers#build-multi-platform-container-images).

`.dockerignore`:

```text
**/.git
**/.vs
**/bin
**/obj
**/node_modules
**/.idea
Dockerfile
.dockerignore
```

---

## 6. azd Service Wiring

### App Service Target

```yaml
name: tdd-azd-{project}
metadata:
  template: tddazd-{project}@1.0.0
infra:
  provider: bicep
  path: ./infra
services:
  web:
    project: ./src/{ProjectName}.Web
    host: appservice
    language: csharp
```

### Container Apps Target

```yaml
name: tdd-azd-{project}
metadata:
  template: tddazd-{project}@1.0.0
infra:
  provider: bicep
  path: ./infra
services:
  web:
    project: ./src/{ProjectName}.Web
    host: containerapp
    language: csharp
    docker:
      path: ./src/{ProjectName}.Web/Dockerfile
```

### AKS Target

```yaml
services:
  web:
    project: ./src/{ProjectName}.Web
    host: aks
    language: csharp
    docker:
      path: ./src/{ProjectName}.Web/Dockerfile
```

### ACI Target

```yaml
services:
  web:
    project: ./src/{ProjectName}.Web
    host: aci
    language: csharp
    docker:
      path: ./src/{ProjectName}.Web/Dockerfile
```

> [!IMPORTANT]
> The `host` field determines how `azd deploy` packages and deploys the app.
> For `appservice`, azd uses `dotnet publish` + zip deploy.
> For container hosts, azd builds the Docker image and pushes to ACR.

---

## 7. Razor Page Patterns

### Entity List Page

```csharp
// Pages/{Entity}/Index.cshtml.cs
public class IndexModel : PageModel
{
    private readonly SampleDataService _dataService;

    public IndexModel(SampleDataService dataService)
    {
        _dataService = dataService;
    }

    public List<{Entity}> Items { get; set; } = new();

    public void OnGet()
    {
        Items = _dataService.Load<{Entity}>("{entity}s.json");
    }
}
```

### Entity Details Page

```csharp
// Pages/{Entity}/Details.cshtml.cs
public class DetailsModel : PageModel
{
    private readonly SampleDataService _dataService;

    public DetailsModel(SampleDataService dataService)
    {
        _dataService = dataService;
    }

    public {Entity}? Item { get; set; }

    public IActionResult OnGet(int id)
    {
        var items = _dataService.Load<{Entity}>("{entity}s.json");
        Item = items.FirstOrDefault(x => x.Id == id);
        if (Item == null)
            return NotFound();
        return Page();
    }
}
```

---

## 8. Visual Theme and Fluent Design

- Derive the visual direction from the user's original scenario prompt. Carry
    its industry, audience, tone, brand cues, and terminology into the
    application shell and content. Use `01-requirements.md` as the fallback when
    the original prompt is unavailable.
- Use Fluent 2 design principles and semantic design tokens for color,
    typography, spacing, elevation, focus, and state. Do not default every
    scenario to Azure blue.
- Use official Microsoft Fluent System Icons for navigation, common actions,
    status, and Foundry chat interactions. Do not create substitute icons when a
    Fluent icon exists.
- Give icon-only controls accessible names and tooltips. Navigation must expose
    a visible current-page state and support keyboard and narrow-screen use.
- Meet WCAG 2.2 AA contrast, avoid color-only status communication, and test
    loading, empty, error, and missing-configuration states.
- Keep layouts professional and task-focused. Avoid decorative card-heavy
    composition; use cards only for repeated records or genuinely grouped data.

## 9. Homepage Dashboard

The `Pages/Index.cshtml` should show a dashboard with:

- Project name and industry context
- Clear routes to each primary workflow through the Fluent navigation shell
- Quick stats (total counts per entity)
- A brief description of the demo scenario

---

## 10. Guardrails

- **DO**: Always use .NET 10 (`net10.0`)
- **DO**: Keep seed data realistic but fictional (no real PII)
- **DO**: Use 10-20 records per entity for meaningful demo data
- **DO**: Include `SeedData/` folder in published output (copy to output)
- **DO**: Validate with `dotnet build` before proceeding
- **DO**: Use the Azure data service SDK when the architecture includes a data endpoint
- **DO**: Use managed identity for Azure runtime access; existing CLI user credentials are for authorized installation/tests
- **DO**: Seed the backend from JSON on first run when the data store is empty
- **DO**: Document the prompt-derived visual theme in `07-webapp-summary.md`
- **DO**: Validate Fluent navigation and responsive behavior at desktop and mobile widths
- **DON'T**: Use consent-dependent Entra sign-in, anonymous bypasses or hard-coded shared demo passwords
- **DON'T**: Use local JSON when a data endpoint is available in the architecture
- **DON'T**: Use Entity Framework — use the native SDK for each data service
- **DON'T**: Add unnecessary NuGet packages beyond the data service SDK
- **DON'T**: Include real personal data in seed files
- **DON'T**: Generate more than 4 entity types (keep demos focused)
