# Reusable .NET hack application

An independent application foundation, not a deployed scenario or learner/coach package.
Its source is independent of every generated scenario.
No scenario data, credentials, approvals, deployment state or claimed runtime success is inherited.

## What is included

- .NET 10 Razor Pages with framework password hashing, cookie authentication, CSRF and role authorization.
- Separate Participant and Coach accounts, generated once with different eight-character random demo passwords.
- Five-failure, five-minute account lockout; two-hour sessions; password hashes instead of stored passwords.
- Local private files for development; Azure Blob account state and session keys for hosted operation.
- A Blob data explorer that needs no per-scenario code: every file in the data container becomes a dataset.
- Self-hosted Fluent UI theme/components, responsive navigation, cards, status badges and accessible help.
- An authenticated real Foundry agent action using a selected dataset, filtered rows or one record.
- A runtime-packaging Dockerfile for an ACR quick build, without a local SDK, Node.js or Docker engine.
- Managed-identity-authenticated Application Insights telemetry, using actual non-secret routing metadata.
- Focused local tests. No credential journals, deployment coordinator, image scanner or retry-receipt framework.

## Run locally

Use the existing .NET 10 SDK and Node.js 22+ on the selected local build host. From this folder:

```powershell
npm ci --no-audit --no-fund
npm run build
dotnet restore tests\FbcHackApp.Tests\FbcHackApp.Tests.csproj
$env:ASPNETCORE_ENVIRONMENT = 'Development'
$env:ASPNETCORE_URLS = 'http://localhost:5080'
$env:APP_PUBLIC_URL = $env:ASPNETCORE_URLS
Push-Location src\FbcHackApp.Web
dotnet run -- --initialize-accounts
dotnet run
```

Standard ASP.NET Core host options are also supported.
Open `participant-access.md` or `coach-access.md` in the app's `.private` folder for readable sign-in instructions.
Each guide contains the actual username and eight-character password, not a placeholder.
Supply the participant guide with the learner's access instructions and the coach guide only to facilitators,
along with the application URL. Matching JSON files remain available for automation.
Set `APP_PUBLIC_URL` during initialization to include the clickable application URL in these guides.
Do not make users locate credentials in technical logs or request Azure/Microsoft sign-in.
Initialization never replaces an existing access directory or account store.
If it fails, stop and inspect the error and existing files; there is no automatic reset or repair loop.
Do not delete an existing account store to make a retry pass.
Use `Pop-Location` after stopping the local server.

Development HTTP is for a trusted local machine only. Hosted cookies require HTTPS.
Local state belongs to one app process; it is not a shared or production storage provider.
These accounts demonstrate app sign-in and role-based access over synthetic data; they are not production identity.
The framework's login and role checks still operate. The separate coach login keeps facilitator-only views and
answers out of the participant workflow; the starter's coach page only demonstrates that role boundary.

## Create another application

Install this local template once, then create an independent copy:

```powershell
dotnet new install .
dotnet new fbc-hack-app --name WorkshopDemo --output C:\Work\WorkshopDemo
```

This registers a local dotnet template, not an Azure deployment.
The name replaces `FbcHackApp` in project paths, namespaces and container commands.
Only install/register the template when you want to change the current user's dotnet template catalog.

The [application-builder contract][builder-contract] requires replacing the HTML/Razor, text, imagery,
JavaScript and CSS to match the supplied data, units, accessibility needs and business workflow.
Change the workspace and coach pages and shared layout as needed, not just the project name.
Use this foundation for hack scenarios that need a business app when its target and login contract fit;
it is not a hack-guidance portal. Write clear, scenario-specific text in plain language.
Add concise, accessible tooltips explaining features and unfamiliar controls or data.
Make help usable with pointer, keyboard and touch, while keeping essential instructions and errors visible.
The data explorer reads `SampleData/` (or `APP_DATA_DIRECTORY`) locally and the private data container when hosted.
Upload files; do not rebuild the page:

| Blob | Display |
| --- | --- |
| `.csv`, `.tsv` | Paged table; ragged rows are reported as a file error |
| `.xlsx`, `.xls`, `.xlsm`, `.xlsb` | One paged table per sheet; first row is the header |
| `.json`, `.jsonl` | Arrays of objects become tables (per top-level property); other objects show as fields |
| `.md`, `.txt`, `.log` | Text view |
| Other | Listed with its size |

Tables have search, column sort, 10-100 rows per page, per-row **View** and lookup by ID. The ID column is
`id` or an id-like name (`orderId`, `sku`, `Order Number`) with unique values; otherwise the row number.
Files over 10 MB, tables over 50,000 rows and parse errors show an explicit error. Parsed files are cached
by ETag. Set `APP_QUEUE_URI` to add a read-only peek of up to 32 Storage Queue messages.
The API is `GET /api/datasets`, `/api/datasets/{id}?q=&sort=&desc=&page=&pageSize=` and
`/api/datasets/{id}/record?key=`, all signed-in and `no-store`. Values render as text, never HTML.
The agent page sends the chosen dataset, filtered rows or one record, up to 64,000 characters, and refuses
larger selections rather than truncating them.
The `/Agent` Razor page is already connected to the canonical real Foundry adapter.
Add only the additional services, data backend and business tests its requirements need.
Do not copy scenario-specific lifecycle scripts into new apps.
Hidden evaluation datasets are a scenario-specific requirement, not a default template feature.

## Hosted configuration and initialization

The scenario's reviewed infrastructure must supply the allowed resources and scoped permissions.
This template does not provision them, assign roles or modify Azure defaults.

| Variable | Required hosted value |
| --- | --- |
| `APP_ACCOUNTS_BLOB_URI` | HTTPS URI for a private account-state blob |
| `APP_SESSION_KEYS_BLOB_URI` | HTTPS URI for the private session-key blob |
| `APP_DATA_CONTAINER_URI` | HTTPS URI of the private participant data container |
| `APP_QUEUE_URI` | Optional HTTPS URI of a Storage Queue to peek |
| `AZURE_CLIENT_ID` | User-assigned managed identity client ID |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | Actual non-secret routing metadata from the Insights resource output |
| `APP_PRIVATE_DIRECTORY` | Optional local directory for generated access files during initialization |
| `APP_PUBLIC_URL` | Optional browser-facing application URL to include in generated sign-in instructions |
| `APP_DISPLAY_NAME` | Optional scenario/company display name in the shared shell |
| `APP_FOUNDRY_PROJECT_ENDPOINT` | Optional existing HTTPS Foundry project endpoint; supply with agent name |
| `APP_FOUNDRY_AGENT_NAME` | Existing named agent, required when the project endpoint is supplied |

Use separate private containers for accounts and session keys and scoped Blob Data Contributor access.
Use a separate scenario-data container with Blob Data Reader access for this read-only data path.
Disable anonymous blob access on the storage account and leave containers private.
The template's shared data route must never point to coach-only or hidden evaluation data;
add a separately authorized coach service/route only when the scenario requires it.
Key Vault is for genuinely required secrets. Blob calls use managed identity, not keys fetched from a vault.
Private containers are not private network endpoints; explicit network isolation needs a policy-compatible design.
The initializer uses the already-signed-in Azure CLI user; hosted requests use managed identity only.
Run `dotnet FbcHackApp.Web.dll --initialize-accounts` once from an authorized workstation with the
account blob URI configured and `ASPNETCORE_ENVIRONMENT=Production`.
Keep generated access files on that workstation, not in the container or build context.
Then run the hosted app with all five required settings. Storage failures are errors, never mock success.
Concurrent blob updates use Azure ETags; a conflict surfaces as an error rather than overwriting account state.
The initializer needs the .NET 10 runtime and existing Azure CLI sign-in on its selected initialization host.
It does not require the SDK. List this conditional dependency in the portable deployment contract;
do not assume remote compilation also moved account initialization or private credential delivery.

This storage path is implemented but requires actual authorized Azure verification before claiming it works live.
The application-builder instructions now select this template when its target and login contract fit;
this is not executable orchestration and does not change repository authentication policy.
If an intake explicitly requires Entra-based application login, reconcile that requirement first;
do not silently substitute this local-account template.

## Connected agent and Fluent UI

Both Foundry settings absent means an explicit unconfigured page with disabled action, not an AI simulation.
Partial/invalid settings fail explicitly. The existing named agent must already be installed with the reviewed
model/tools and workload project permissions. This template does not create that agent or grant access.
The action requires sign-in and CSRF, validates a 2,000-character question and uses a 90-second deadline.
It sends only the server-owned participant-visible JSON (up to 64,000 characters), never a client-supplied Blob path.
For larger inputs, implement the scenario's actual record selection rather than silently truncating data.
It displays only completed assistant text as encoded text, not executable HTML/Markdown.
HTTP, credential, data and incomplete-response failures remain explicit errors; no fallback answer is generated.
Local development uses the already-selected Azure CLI identity only when the configured action is invoked.
Hosted invocation uses the explicit workload managed identity. Local HTTP doubles do not prove Azure access.

Fluent UI Web Components 3.3.0 provides buttons, badges and tooltips; Fluent tokens 1.0.0-alpha.25
(the library's current theme dependency) style the shell and semantic Razor cards. No Fluent Card element
ships in that release, so cards remain native HTML styled with the same tokens.
Selected Fluent System Icons 1.1.348 and the small esbuild 0.28.2 bundle are built locally into
`wwwroot/lib/fluentui`; MIT/tslib notices are copied alongside. No CDN is required at runtime.
Generated assets and `node_modules` are not copied as template source; build them on the selected build host.
The Dockerfile builds the frontend assets in its Node build stage; it does not run scenario test suites.
Native sign-in/logout/question forms still work without the component module; record search requires JavaScript.
Keep essential instructions visible, not hidden in tooltips.
Follow [industry-image sourcing][imagery] once the industry is known: licensed downloads, local optimized
assets, alt text and recorded source/credits. The generic starter deliberately has no stock-photo dependency.

## Opt-in source assembly

Use the [repository assembly helper][assembly] to copy selected components into a new workspace without
installing a global dotnet template. It can map saved azd/ARM outputs into
`src/FbcHackApp.Web/.local/appsettings.json`. That file is read before environment/command-line overrides and
excluded from source copies, Git, Docker upload and publish; it is not hosted deployment configuration.
It is outside `.private`, so it does not prevent the existing one-time account initializer from running.
The helper does not query Azure, initialize/reset accounts, upload fixtures, assign roles or deploy anything.
Complete those reviewed steps through the scenario's existing lifecycle.

## Cloud image build

ACR quick builds can build this .NET image without Docker on the developer's computer.
After the user has approved the exact registry, build scope, source upload and charges:

```powershell
az acr build --registry <reviewed-registry> --image <reviewed-repository>:<version> --file Dockerfile .
```

Use a reviewed, credential-free source copy as the build context.
The ignore file excludes local state and access notes; do not put secrets elsewhere under `src`.
Registry existence and `AcrPush` do not by themselves establish permission or eligibility to run ACR Tasks.
Do not grant extra roles, enable registry admin, or use a different cloud service to bypass a denial.
The registry administrator must confirm the allowed build operation.
Microsoft currently notes ACR Tasks restrictions for Azure free-credit subscriptions.
No ACR build or cloud deployment is performed by local tests.
Resolve and use the built digest in the scenario's existing Bicep/azd deployment path.
Do not replace that path with an unreviewed deployment script.

The Dockerfile restores, builds frontend assets and publishes **only the app** before copying the runtime output.
It does not restore test projects, execute .NET/JavaScript tests or carry test markers into the runtime image.
SDK/Node dependencies are inside build stages, not on the deployment workstation or in the runtime image.
Keep the approved `NuGet.Config` in the build context; the build does not inherit workstation feed settings.
Adapt app paths when renaming the template, including the Dockerfile and narrow deny-by-default ignore file.
Test projects remain available for optional builder maintenance, separate from ordinary runtime packaging.
Do not generate a bespoke scenario mock suite or lifecycle test coordinator just to build this shared viewer.

For FBC scenarios, use the existing deployment review, not an additional build approval:

1. Complete source and static schema/resource-policy checks. Record any unrun app tests as deferred/not run.
   The runtime image build is not an application test result and does not promise tests will execute in ACR.
1. Include `details.remoteBuild` in the consolidated deployment review: `registry`, unique `image` repository/tag,
   `cost`, `"sourceUpload": true` and `"buildBeforeRollout": true`, describing app-only runtime packaging.
   Review the exact public source exclusions, registry build permissions, base-image/feed access and timeout.
   Preserve actual source-bound build evidence and the immutable digest, without adding a separate receipt/profile
   framework. The historical `testsBeforeRollout` review field is compatible, not a promise this image runs tests.
1. After actual deployment approval, provision only the reviewed foundation with Bicep/azd if needed.
   The design must defer the first application revision until its image exists; never use a fake successful image.
   Bicep/application owners must wire this ordering into the scenario's existing azd lifecycle.
1. Run the reviewed `az acr build` command above or reuse an already published, suitable immutable image.
   If a timeout occurs, inspect the existing run before any retry; do not start a duplicate build.
   Do not invoke a legacy helper/profile that still insists this Dockerfile executes scenario tests.
1. Resolve the actual image digest, initialize data/accounts after foundation outputs and roles are ready,
   then deploy the [shared viewer phase][foundation]. Apply actual agent endpoint/name settings only after
   the real project/model/agent producers finish. Preserve actual build/rollout results in existing evidence.
   A plan, compilation or successful image build alone does not establish deployment completion.
   `applicationBuild` in existing local validation may be passed/reused or reasoned deferred with
   `executionLocation: 'acr'`; deferred build status is not a successful cloud build.

In-scope application repairs reuse matching deployment authority but require fresh build evidence.
Changes to upload exclusions, build definition, permissions, target or cost need a matching updated scope review.
Do not upload `.azure`, private access notes, protected inputs or arbitrary scenario folders.
Do not mark Azure security, private storage, managed identity or Foundry acceptance passed from an image build.
Actual ACR and clean-host deployment still require authorized verification.

## Application telemetry

Official guidance reviewed December 30, 2026 UTC recommends the [Microsoft OpenTelemetry distro][telemetry]
for new ASP.NET Core instrumentation. This app pins the published `Microsoft.OpenTelemetry` 1.2.0 package
and uses its documented `UseMicrosoftOpenTelemetry` / Azure Monitor credential configuration.
Only this one instrumentation dependency was added; no local .NET restore, build or Docker execution was
performed for this maintenance. The selected cloud build must restore/build it before runtime acceptance.

Hosted startup requires `APPLICATIONINSIGHTS_CONNECTION_STRING`. This is routing metadata, not an access secret:
the [shared baseline][foundation] disables Insights local auth, scopes Monitoring Metrics Publisher to the app
identity and passes the actual provider connection string directly as configuration.
The exporter explicitly uses that same `ManagedIdentityCredential`; there is no key/local-auth fallback.
Optional local telemetry uses the existing signed-in Azure CLI identity, not automatic credentials or sign-in.
Account initialization does not start the web host or require telemetry configuration.
Offline telemetry storage is disabled; avoid copying telemetry onto an ephemeral container filesystem.
Never add body/prompt/account-state logging. Request/dependency telemetry is separate from ACA platform logs.

The [official authentication guidance][telemetry-auth] requires authorized ingestion; successful startup does
not prove telemetry arrived. After authorized deployment, generate a safe request and verify actual
workspace-backed application traces/requests plus the baseline's Dedicated console/system log route.
If MI ingestion or provider diagnostic readback fails, report it and keep the affected acceptance blocked.
Never enable local auth/shared keys or accept a null Dedicated readback to manufacture a passing result.

## Validation and boundaries

```powershell
dotnet test tests\FbcHackApp.Tests\FbcHackApp.Tests.csproj
npm test
dotnet publish src\FbcHackApp.Web\FbcHackApp.Web.csproj -c Release -o <local-output-directory>
```

Local tests cover login, authorization, lockout, initialization, JSON ingestion/display/filtering,
authenticated agent payload/result encoding, CSRF, invalid input and upstream errors.
They use public synthetic fixtures, not a local imitation of Azure privacy infrastructure.
Local privacy checks are limited to app authorization and keeping private files out of served/published content.
Azure configuration/access checks remain deferred until authorized deployment, not assumed successful.
They do not prove ACR eligibility, image startup, Azure Blob permissions, Foundry calls or deployed acceptance.
The template contains no health endpoint or pretend AI response.
It is a minimal reusable starting point, not a security certification.

## Keep the shared support boundary

Protected answer keys and held-back evaluation data are scenario-specific requirements, not default app features.
Reuse the framework local accounts, Azure data access and configured real-agent adapter.
Do not inherit generated journals, coordination receipts or custom container scanners into each new scenario.
Do not confuse ASP.NET session-protection keys with a hack's private answer keys.

References:

- [Builder account rules][accounts]
- [ACR quick builds](https://learn.microsoft.com/azure/container-registry/container-registry-quickstart-task-cli)
- [Disable anonymous Blob access](https://learn.microsoft.com/azure/storage/blobs/anonymous-read-access-prevent)
- [Managed identity for .NET][managed-identity]

[builder-contract]:
  ../../.github/skills/az-webapp-development/SKILL.md#template-adaptation-and-quality-check-contract
[accounts]:
  ../../.github/skills/hack-builder-workflow/SKILL.md#sample-application-accounts-and-azure-resource-access
[managed-identity]: https://learn.microsoft.com/dotnet/azure/sdk/authentication/user-assigned-managed-identity
[imagery]: ../../.github/skills/az-webapp-development/SKILL.md#industry-imagery
[assembly]: ../README.md#assemble-selected-components
[foundation]: ../azure-foundation/README.md
[telemetry]: https://learn.microsoft.com/azure/azure-monitor/app/opentelemetry-enable?tabs=aspnetcore
[telemetry-auth]: https://learn.microsoft.com/azure/azure-monitor/app/azure-ad-authentication?tabs=aspnetcore
