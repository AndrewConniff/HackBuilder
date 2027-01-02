using System.Security.Claims;
using Azure.Core;
using Azure.Identity;
using Azure.Storage.Blobs;
using Azure.Storage.Queues;
using FbcHackApp.Web.Security;
using FbcHackApp.Web.Services;
using Microsoft.AspNetCore.Authentication.Cookies;
using Microsoft.AspNetCore.DataProtection;
using Microsoft.AspNetCore.HttpOverrides;
using Microsoft.AspNetCore.Identity;
using Microsoft.OpenTelemetry;

var initialize = args.Contains("--initialize-accounts", StringComparer.Ordinal);
var builder = WebApplication.CreateBuilder(args.Where(arg => arg != "--initialize-accounts").ToArray());
var local = builder.Environment.IsDevelopment() || builder.Environment.IsEnvironment("Testing");
builder.Configuration.AddJsonFile(".local/appsettings.json", optional: true, reloadOnChange: false)
    .AddEnvironmentVariables().AddCommandLine(args.Where(arg => arg != "--initialize-accounts").ToArray());
var stateDirectory = Path.GetFullPath(
    builder.Configuration["APP_STATE_DIRECTORY"] ?? "App_Data", builder.Environment.ContentRootPath);

TokenCredential? credential = null;
AccountStore accounts;
if (local)
{
    accounts = new AccountStore(stateDirectory);
}
else
{
    credential = initialize
        ? new AzureCliCredential()
        : new ManagedIdentityCredential(ManagedIdentityId.FromUserAssignedClientId(
            builder.Configuration["AZURE_CLIENT_ID"]
            ?? throw new InvalidOperationException("AZURE_CLIENT_ID is required for the hosted managed identity.")));
    accounts = new AccountStore(new BlobClient(
        HostedSettings.BlobUri(builder.Configuration, "APP_ACCOUNTS_BLOB_URI"), credential));
}

if (initialize)
{
    var privateDirectory = Path.GetFullPath(
        builder.Configuration["APP_PRIVATE_DIRECTORY"] ?? ".private", builder.Environment.ContentRootPath);
    var applicationUrl = builder.Configuration["APP_PUBLIC_URL"];
    await AccountInitializer.InitializeAsync(accounts, privateDirectory,
        applicationUrl is null ? null : new Uri(applicationUrl, UriKind.Absolute));
    Console.WriteLine($"Participant instructions: {Path.Combine(privateDirectory, "participant-access.md")}");
    Console.WriteLine($"Coach instructions: {Path.Combine(privateDirectory, "coach-access.md")}");
    return;
}

var telemetryConnection = builder.Configuration["APPLICATIONINSIGHTS_CONNECTION_STRING"];
if (!local && string.IsNullOrWhiteSpace(telemetryConnection))
    throw new InvalidOperationException("APPLICATIONINSIGHTS_CONNECTION_STRING is required for hosted telemetry.");
if (!string.IsNullOrWhiteSpace(telemetryConnection))
    builder.UseMicrosoftOpenTelemetry(options =>
    {
        options.Exporters = ExportTarget.AzureMonitor;
        options.AzureMonitor.ConnectionString = telemetryConnection;
        options.AzureMonitor.DisableOfflineStorage = true;
    });

_ = await accounts.ReadAsync();
var dataDirectory = Path.GetFullPath(
    builder.Configuration["APP_DATA_DIRECTORY"] ?? "SampleData", builder.Environment.ContentRootPath);
IDataSource source = local
    ? new LocalDataSource(dataDirectory)
    : new BlobDataSource(new BlobContainerClient(
        HostedSettings.ContainerUri(builder.Configuration, "APP_DATA_CONTAINER_URI"), credential!));
var queue = string.IsNullOrWhiteSpace(builder.Configuration["APP_QUEUE_URI"])
    ? null
    : new QueueDataSource(new QueueClient(HostedSettings.ContainerUri(builder.Configuration, "APP_QUEUE_URI"),
        credential ?? new AzureCliCredential()));
builder.Services.AddSingleton(new DataCatalog(source, queue));
builder.Services.AddSingleton<TokenCredential>(credential ?? new AzureCliCredential());
builder.Services.AddHttpClient("Foundry", client => client.Timeout = TimeSpan.FromSeconds(90))
    .ConfigurePrimaryHttpMessageHandler(() => new HttpClientHandler { AllowAutoRedirect = false });
builder.Services.AddTransient<ScenarioAgent>();
builder.Services.AddSingleton(accounts);
builder.Services.AddSingleton(TimeProvider.System);
builder.Services.AddSingleton<IPasswordHasher<AppAccount>, PasswordHasher<AppAccount>>();
builder.Services.AddSingleton<AccountService>();
builder.Services.AddRazorPages(options =>
{
    options.Conventions.AuthorizeFolder("/");
    options.Conventions.AllowAnonymousToPage("/Account/Login");
    options.Conventions.AuthorizePage("/Coach", "Coach");
});
builder.Services.AddAuthorizationBuilder().AddPolicy("Coach", policy => policy.RequireRole("Coach"));
builder.Services.AddAuthentication(CookieAuthenticationDefaults.AuthenticationScheme).AddCookie(options =>
{
    options.Cookie.Name = local ? "fbc-session" : "__Host-fbc-session";
    options.Cookie.HttpOnly = true;
    options.Cookie.SecurePolicy = local ? CookieSecurePolicy.SameAsRequest : CookieSecurePolicy.Always;
    options.Cookie.SameSite = SameSiteMode.Lax;
    options.LoginPath = "/Account/Login";
    options.ExpireTimeSpan = TimeSpan.FromHours(2);
    options.SlidingExpiration = false;
    options.Events.OnRedirectToAccessDenied = context =>
    {
        context.Response.StatusCode = StatusCodes.Status403Forbidden;
        return Task.CompletedTask;
    };
    options.Events.OnValidatePrincipal = async context =>
    {
        var stored = await accounts.ReadAsync();
        var current = stored.SingleOrDefault(account => account.Username == context.Principal?.Identity?.Name);
        if (current is null
            || current.SecurityStamp != context.Principal?.FindFirstValue("security-stamp")
            || current.Role != context.Principal?.FindFirstValue(ClaimTypes.Role))
            context.RejectPrincipal();
    };
});

var protection = builder.Services.AddDataProtection().SetApplicationName("FbcHackApp");
if (local)
    protection.PersistKeysToFileSystem(new DirectoryInfo(Path.Combine(stateDirectory, "keys")));
else
    protection.PersistKeysToAzureBlobStorage(
        HostedSettings.BlobUri(builder.Configuration, "APP_SESSION_KEYS_BLOB_URI"), credential!);

var app = builder.Build();
if (!local)
{
    // Container Apps terminates TLS at its ingress; without this the app sees http and builds http redirects.
    var forwarded = new ForwardedHeadersOptions
    {
        ForwardedHeaders = ForwardedHeaders.XForwardedFor | ForwardedHeaders.XForwardedProto,
    };
    forwarded.KnownIPNetworks.Clear();
    forwarded.KnownProxies.Clear();
    app.UseForwardedHeaders(forwarded);
}
app.UseExceptionHandler(handler => handler.Run(async context =>
{
    context.Response.StatusCode = StatusCodes.Status500InternalServerError;
    await context.Response.WriteAsync("The request failed. Ask the operator to check the application logs.");
}));
if (!local)
    app.UseHsts();
app.UseStaticFiles();
app.UseRouting();
app.UseAuthentication();
app.UseAuthorization();
var api = app.MapGroup("/api/datasets").RequireAuthorization().AddEndpointFilter(async (context, next) =>
{
    context.HttpContext.Response.Headers.CacheControl = "no-store";
    return await next(context);
});
api.MapGet("", async (DataCatalog catalog, CancellationToken cancellationToken) =>
    TypedResults.Json((await catalog.ListAsync(cancellationToken)).Select(set => new
    {
        set.Id, set.Name, set.Source, set.Kind, set.Columns, set.KeyColumn, set.Error, Count = set.Rows.Count,
    })));
api.MapGet("/{id}", async Task<IResult> (string id, DataCatalog catalog, CancellationToken cancellationToken,
    string? q = null, string? sort = null, bool desc = false, int page = 1, int pageSize = 25) =>
{
    var set = await catalog.FindAsync(id, cancellationToken);
    if (set is null)
        return Results.NotFound();
    var rows = set.Kind == DataKind.Table ? DataCatalog.Query(set, q, sort, desc, page, pageSize) : null;
    return Results.Json(new
    {
        set.Id, set.Name, set.Source, set.Kind, set.Columns, set.KeyColumn, set.Document, set.Text, set.Size,
        set.Error, Data = rows,
    });
});
api.MapGet("/{id}/record", async Task<IResult> (string id, string key, DataCatalog catalog,
    CancellationToken cancellationToken) =>
{
    var set = await catalog.FindAsync(id, cancellationToken);
    var row = set is null ? null : DataCatalog.Record(set, key);
    return row is null ? Results.NotFound() : Results.Json(new { set!.Id, set.Name, set.KeyColumn, row.Key, row.Values });
});
app.MapRazorPages();
app.Run();

/// <summary>Exposes the application entry point to its local integration tests.</summary>
public partial class Program;
