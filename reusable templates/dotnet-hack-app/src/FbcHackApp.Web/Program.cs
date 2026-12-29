using System.Security.Claims;
using Azure.Core;
using Azure.Identity;
using Azure.Storage.Blobs;
using FbcHackApp.Web.Security;
using FbcHackApp.Web.Services;
using Microsoft.AspNetCore.Authentication.Cookies;
using Microsoft.AspNetCore.DataProtection;
using Microsoft.AspNetCore.Identity;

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

_ = await accounts.ReadAsync();
var data = local
    ? new ScenarioData(Path.Combine(builder.Environment.ContentRootPath, "SampleData", "scenario.json"))
    : new ScenarioData(new BlobClient(
        HostedSettings.BlobUri(builder.Configuration, "APP_DATA_BLOB_URI"), credential!));
builder.Services.AddSingleton(data);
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
app.MapGet("/scenario-data", async (ScenarioData source, HttpContext context, CancellationToken cancellationToken) =>
{
    context.Response.Headers.CacheControl = "no-store";
    return TypedResults.Json(await source.ReadAsync(cancellationToken));
}).RequireAuthorization();
app.MapRazorPages();
app.Run();

/// <summary>Exposes the application entry point to its local integration tests.</summary>
public partial class Program;
