using System.Net;
using System.Text.Json;
using System.Text.RegularExpressions;
using Azure;
using Azure.Core;
using FbcHackApp.Web.Security;
using FbcHackApp.Web.Services;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;

namespace FbcHackApp.Tests;

/// <summary>Exercises the reusable app without contacting Azure or running a deployment.</summary>
public sealed class ApplicationTests
{
    /// <summary>Verifies private initialization and rejects accidental account replacement.</summary>
    [Fact]
    public async Task Initialization_generates_separate_credentials_and_never_resets_accounts()
    {
        using var factory = new AppFactory();
        var stored = await factory.Store.ReadAsync();
        Assert.NotEqual(factory.Password("participant"), factory.Password("coach"));
        Assert.All(stored, account => Assert.NotEqual(factory.Password(account.Username), account.PasswordHash));
        foreach (var account in stored)
        {
            var password = factory.Password(account.Username);
            Assert.Matches("^[A-Za-z2-9]{8}$", password);
            var instructions = await File.ReadAllTextAsync(
                Path.Combine(factory.PrivateDirectory, $"{account.Username}-access.md"));
            Assert.Contains($"Username: `{account.Username}`", instructions);
            Assert.Contains($"Password: `{password}`", instructions);
            Assert.Contains("https://example.invalid/app", instructions);
            var otherUsername = account.Role == "Coach" ? "participant" : "coach";
            Assert.DoesNotContain(factory.Password(otherUsername), instructions);
        }
        var original = await File.ReadAllTextAsync(Path.Combine(factory.StateDirectory, "accounts.json"));
        await Assert.ThrowsAsync<IOException>(() =>
            AccountInitializer.InitializeAsync(factory.Store, factory.PrivateDirectory));
        Assert.Equal(original, await File.ReadAllTextAsync(Path.Combine(factory.StateDirectory, "accounts.json")));
    }

    /// <summary>Proves the signed-in workspace and a participant's inability to become a coach.</summary>
    [Fact]
    public async Task Participant_login_unlocks_workspace_but_not_coach_actions()
    {
        using var factory = new AppFactory();
        using var client = factory.Client();
        var anonymous = await client.GetAsync("/");
        Assert.Equal(HttpStatusCode.Redirect, anonymous.StatusCode);
        Assert.Equal("/Account/Login", new Uri(client.BaseAddress!, anonymous.Headers.Location!).AbsolutePath);
        var login = await LoginAsync(client, "participant", factory.Password("participant"));
        Assert.Equal(HttpStatusCode.Redirect, login.StatusCode);
        Assert.Contains("HttpOnly", string.Join(";", login.Headers.GetValues("Set-Cookie")),
            StringComparison.OrdinalIgnoreCase);
        Assert.Contains("Scenario workspace", await client.GetStringAsync("/"));
        Assert.Equal(HttpStatusCode.Forbidden, (await client.GetAsync("/Coach")).StatusCode);
        Assert.Equal(HttpStatusCode.NotFound, (await client.GetAsync("/.private/coach-access.json")).StatusCode);
        Assert.Equal(HttpStatusCode.NotFound, (await client.GetAsync("/.private/coach-access.md")).StatusCode);
        Assert.Equal(HttpStatusCode.NotFound, (await client.GetAsync("/App_Data/accounts.json")).StatusCode);
    }

    /// <summary>Checks coach access and antiforgery-protected logout.</summary>
    [Fact]
    public async Task Coach_can_sign_out_only_with_a_valid_post()
    {
        using var factory = new AppFactory();
        using var client = factory.Client();
        await LoginAsync(client, "coach", factory.Password("coach"));
        var coach = await client.GetStringAsync("/Coach");
        Assert.Contains("Coach workspace", coach);
        Assert.Equal(HttpStatusCode.MethodNotAllowed, (await client.GetAsync("/Account/Logout")).StatusCode);
        Assert.Equal(HttpStatusCode.BadRequest,
            (await client.PostAsync("/Account/Logout", Form())).StatusCode);
        var logout = await client.PostAsync("/Account/Logout", Form(("__RequestVerificationToken", Token(coach))));
        Assert.Equal(HttpStatusCode.Redirect, logout.StatusCode);
        Assert.Equal(HttpStatusCode.Redirect, (await client.GetAsync("/")).StatusCode);
    }

    /// <summary>Checks that failed logins cannot bypass lockout or echo a password into HTML.</summary>
    [Fact]
    public async Task Lockout_persists_across_service_instances_and_then_expires()
    {
        using var factory = new AppFactory();
        var service = new AccountService(factory.Store, new PasswordHasher<AppAccount>(), TimeProvider.System);
        for (var attempt = 0; attempt < 5; attempt++)
            Assert.Null(await service.AuthenticateAsync("participant", "incorrect-test-password"));
        var recreated = new AccountService(factory.Store, new PasswordHasher<AppAccount>(), TimeProvider.System);
        Assert.Null(await recreated.AuthenticateAsync("participant", factory.Password("participant")));
        var later = new AccountService(factory.Store, new PasswordHasher<AppAccount>(),
            new FixedTimeProvider(DateTimeOffset.UtcNow.AddMinutes(6)));
        Assert.NotNull(await later.AuthenticateAsync("participant", factory.Password("participant")));

        using var client = factory.Client();
        var failed = await LoginAsync(client, "participant", "not-a-real-password-marker");
        var html = await failed.Content.ReadAsStringAsync();
        Assert.Contains("Sign-in failed", html);
        Assert.DoesNotContain("not-a-real-password-marker", html);
    }

    /// <summary>Checks CSRF validation, local-only redirects and server-owned role claims.</summary>
    [Fact]
    public async Task Login_rejects_missing_csrf_and_ignores_external_redirects_and_role_inputs()
    {
        using var factory = new AppFactory();
        using var client = factory.Client();
        Assert.Equal(HttpStatusCode.BadRequest, (await client.PostAsync("/Account/Login",
            Form(("Username", "participant"), ("Password", factory.Password("participant"))))).StatusCode);
        var page = await client.GetStringAsync("/Account/Login");
        var login = await client.PostAsync("/Account/Login", Form(
            ("Username", "participant"), ("Password", factory.Password("participant")),
            ("Role", "Coach"), ("ReturnUrl", "https://example.invalid/"),
            ("__RequestVerificationToken", Token(page))));
        Assert.Equal("/", login.Headers.Location!.OriginalString);
        Assert.Equal(HttpStatusCode.Forbidden, (await client.GetAsync("/Coach")).StatusCode);
    }

    /// <summary>Checks that replacing account state invalidates an existing session.</summary>
    [Fact]
    public async Task Changing_the_security_stamp_revokes_the_existing_cookie()
    {
        using var factory = new AppFactory();
        using var client = factory.Client();
        await LoginAsync(client, "participant", factory.Password("participant"));
        await factory.Store.UpdateAsync(accounts =>
        {
            var index = accounts.FindIndex(account => account.Username == "participant");
            accounts[index] = accounts[index] with { SecurityStamp = "changed-for-test" };
            return true;
        });
        Assert.Equal(HttpStatusCode.Redirect, (await client.GetAsync("/")).StatusCode);
    }

    /// <summary>Proves a dependency failure is an error, not an anonymous bypass or a success page.</summary>
    [Fact]
    public async Task Broken_account_state_returns_a_visible_failure_without_private_details()
    {
        using var factory = new AppFactory();
        using var client = factory.Client();
        await LoginAsync(client, "participant", factory.Password("participant"));
        await File.WriteAllTextAsync(Path.Combine(factory.StateDirectory, "accounts.json"), "invalid-json");
        var response = await client.GetAsync("/");
        Assert.Equal(HttpStatusCode.InternalServerError, response.StatusCode);
        var message = await response.Content.ReadAsStringAsync();
        Assert.Contains("request failed", message);
        Assert.DoesNotContain(factory.RootDirectory, message);
    }

    /// <summary>Lists, pages, searches, sorts and looks up JSON and CSV data behind the login.</summary>
    [Fact]
    public async Task Datasets_require_login_and_page_search_sort_and_look_up_records()
    {
        using var factory = new AppFactory();
        File.WriteAllText(Path.Combine(factory.DataDirectory, "orders.csv"),
            "orderId,amount\n" + string.Concat(Enumerable.Range(1, 12).Select(n => $"ORD-{n},{n * 10}\n")));
        using var client = factory.Client();
        Assert.Equal(HttpStatusCode.Unauthorized, (await client.GetAsync("/api/datasets")).StatusCode);
        await LoginAsync(client, "participant", factory.Password("participant"));

        var listed = await client.GetAsync("/api/datasets");
        Assert.Equal("no-store", listed.Headers.CacheControl!.ToString());
        using var datasets = JsonDocument.Parse(await listed.Content.ReadAsStringAsync());
        Assert.Equal(["orders-csv", "scenario-json-records"],
            datasets.RootElement.EnumerateArray().Select(set => set.GetProperty("id").GetString()));

        using var page = JsonDocument.Parse(await client.GetStringAsync(
            "/api/datasets/orders-csv?sort=amount&desc=true&page=2&pageSize=5"));
        var data = page.RootElement.GetProperty("data");
        Assert.Equal(3, data.GetProperty("pages").GetInt32());
        Assert.Equal("ORD-7", data.GetProperty("rows")[0].GetProperty("key").GetString());
        using var search = JsonDocument.Parse(await client.GetStringAsync("/api/datasets/orders-csv?q=ord-1"));
        Assert.Equal(4, search.RootElement.GetProperty("data").GetProperty("matching").GetInt32());

        using var record = JsonDocument.Parse(
            await client.GetStringAsync("/api/datasets/orders-csv/record?key=ord-12"));
        Assert.Equal("120", record.RootElement.GetProperty("values").GetProperty("amount").GetString());
        Assert.Equal(HttpStatusCode.NotFound,
            (await client.GetAsync("/api/datasets/orders-csv/record?key=ORD-99")).StatusCode);
        Assert.Equal(HttpStatusCode.NotFound, (await client.GetAsync("/api/datasets/missing")).StatusCode);

        using var records = JsonDocument.Parse(await client.GetStringAsync("/api/datasets/scenario-json-records"));
        var values = records.RootElement.GetProperty("data").GetProperty("rows")[0].GetProperty("values");
        Assert.Equal(120, values.GetProperty("planned").GetInt32());
        Assert.Equal("public fixture", values.GetProperty("details").GetProperty("source").GetString());
    }

    /// <summary>Reads every Excel sheet with numbers, dates and de-duplicated headers.</summary>
    [Fact]
    public void Excel_sheets_become_separate_typed_tables()
    {
        var content = File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "Fixtures", "stock.xlsx"));
        var sets = DataReaders.Read("stock.xlsx", content);
        Assert.Equal(["stock-xlsx-stock", "stock-xlsx-notes"], sets.Select(set => set.Id));
        var stock = sets[0];
        Assert.Equal(["sku", "quantity", "counted", "sku (2)"], stock.Columns);
        Assert.Equal("sku", stock.KeyColumn);
        Assert.Equal(2, stock.Rows.Count);
        Assert.Equal(3.5, stock.Rows[1]["quantity"]);
        Assert.Equal("2026-10-02", stock.Rows[1]["counted"]);
    }

    /// <summary>A table without an id-like column still gets its unique leading column as the lookup key.</summary>
    [Fact]
    public void A_unique_leading_column_is_the_key_when_no_column_looks_like_an_id()
    {
        var csv = "red_item_type,owner\nSafety,Priya\nLegal,Owen\n"u8.ToArray();
        Assert.Equal("red_item_type", DataReaders.Read("contacts.csv", csv)[0].KeyColumn);
        var repeated = "category,owner\nSafety,Priya\nSafety,Owen\n"u8.ToArray();
        Assert.Null(DataReaders.Read("contacts.csv", repeated)[0].KeyColumn);
    }

    /// <summary>A bad file is an explicit error beside good ones; a missing source is a failure.</summary>
    [Fact]
    public async Task Bad_files_show_errors_and_a_missing_source_fails()
    {
        using var factory = new AppFactory();
        File.WriteAllText(Path.Combine(factory.DataDirectory, "bad.json"), "not-valid-json");
        File.WriteAllText(Path.Combine(factory.DataDirectory, "short.csv"), "a,b\n1\n");
        using var client = factory.Client();
        await LoginAsync(client, "participant", factory.Password("participant"));
        using var datasets = JsonDocument.Parse(await client.GetStringAsync("/api/datasets"));
        var errors = datasets.RootElement.EnumerateArray()
            .Where(set => set.GetProperty("error").ValueKind == JsonValueKind.String)
            .Select(set => set.GetProperty("source").GetString());
        Assert.Equal(["bad.json", "short.csv"], errors);
        Directory.Delete(factory.DataDirectory, true);
        Assert.Equal(HttpStatusCode.InternalServerError, (await client.GetAsync("/api/datasets")).StatusCode);
    }

    /// <summary>Sends one looked-up record and rejects oversized selections before calling the agent.</summary>
    [Fact]
    public async Task Agent_action_sends_the_selected_record_and_refuses_oversized_selections()
    {
        using var factory = new AppFactory(HttpStatusCode.OK);
        File.WriteAllText(Path.Combine(factory.DataDirectory, "big.csv"),
            "id,note\n1,small\n2," + new string('x', 70_000) + "\n");
        using var client = factory.Client();
        await LoginAsync(client, "participant", factory.Password("participant"));
        var page = await client.GetStringAsync("/Agent");
        var token = ("__RequestVerificationToken", Token(page));
        var tooBig = await client.PostAsync("/Agent", Form(("Question", "Summarize"), ("Dataset", "big-csv"), token));
        Assert.Equal(HttpStatusCode.BadRequest, tooBig.StatusCode);
        Assert.Contains("64,000", await tooBig.Content.ReadAsStringAsync());
        Assert.Equal(0, factory.AgentRequests);
        var one = await client.PostAsync("/Agent",
            Form(("Question", "Summarize"), ("Dataset", "big-csv"), ("RecordKey", "1"), token));
        Assert.Equal(HttpStatusCode.OK, one.StatusCode);
        using var body = JsonDocument.Parse(factory.AgentBody!);
        var input = body.RootElement.GetProperty("input").GetString()!;
        Assert.Contains("small", input);
        Assert.DoesNotContain("xxxx", input);
    }

    /// <summary>Proves the authenticated action submits server-owned records and encodes the actual reply.</summary>
    [Fact]
    public async Task Agent_action_uses_real_adapter_and_never_renders_reply_as_markup()
    {
        using var factory = new AppFactory(HttpStatusCode.OK);
        using var client = factory.Client();
        Assert.Equal(HttpStatusCode.Redirect, (await client.GetAsync("/Agent")).StatusCode);
        await LoginAsync(client, "participant", factory.Password("participant"));
        var page = await client.GetStringAsync("/Agent");
        Assert.Equal(HttpStatusCode.BadRequest, (await client.PostAsync("/Agent",
            Form(("Question", "Explain the records")))).StatusCode);
        Assert.Equal(0, factory.AgentRequests);
        var response = await client.PostAsync("/Agent", Form(
            ("Question", "Explain the records"), ("__RequestVerificationToken", Token(page))));
        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        Assert.True(response.Headers.CacheControl!.NoStore);
        var html = await response.Content.ReadAsStringAsync();
        Assert.Contains("&lt;script&gt;literal response&lt;/script&gt;", html);
        Assert.DoesNotContain("<script>literal response</script>", html);
        using var body = JsonDocument.Parse(factory.AgentBody!);
        Assert.Equal("example-agent", body.RootElement.GetProperty("agent_reference").GetProperty("name").GetString());
        Assert.Contains("\"planned\":120", body.RootElement.GetProperty("input").GetString());
        Assert.Contains("Explain the records", body.RootElement.GetProperty("input").GetString());
        Assert.Equal(1, factory.AgentRequests);
    }

    /// <summary>Checks missing configuration and invalid questions cannot become fake successful agent calls.</summary>
    [Fact]
    public async Task Agent_action_has_explicit_unconfigured_and_invalid_input_states()
    {
        using var unconfigured = new AppFactory();
        using var unconfiguredClient = unconfigured.Client();
        await LoginAsync(unconfiguredClient, "participant", unconfigured.Password("participant"));
        var missing = await unconfiguredClient.GetStringAsync("/Agent");
        Assert.Contains("Agent connection not configured", missing);
        Assert.Equal(HttpStatusCode.ServiceUnavailable, (await unconfiguredClient.PostAsync("/Agent",
            Form(("Question", "Question"), ("__RequestVerificationToken", Token(missing))))).StatusCode);

        using var configured = new AppFactory(HttpStatusCode.OK);
        using var client = configured.Client();
        await LoginAsync(client, "participant", configured.Password("participant"));
        var page = await client.GetStringAsync("/Agent");
        foreach (var question in new[] { "", "   ", new string('x', 2001) })
        {
            Assert.Equal(HttpStatusCode.BadRequest, (await client.PostAsync("/Agent",
                Form(("Question", question), ("__RequestVerificationToken", Token(page))))).StatusCode);
        }
        Assert.Equal(0, configured.AgentRequests);
    }

    /// <summary>Shows upstream failures explicitly without returning private service content or invented answers.</summary>
    [Fact]
    public async Task Agent_service_failure_returns_error_not_an_answer()
    {
        using var factory = new AppFactory(HttpStatusCode.Forbidden);
        using var client = factory.Client();
        await LoginAsync(client, "participant", factory.Password("participant"));
        var page = await client.GetStringAsync("/Agent");
        var response = await client.PostAsync("/Agent", Form(
            ("Question", "Question"), ("__RequestVerificationToken", Token(page))));
        Assert.Equal(HttpStatusCode.InternalServerError, response.StatusCode);
        var html = await response.Content.ReadAsStringAsync();
        Assert.Contains("request failed", html);
        Assert.DoesNotContain("private upstream detail", html);
        Assert.DoesNotContain("Agent response", html);
    }

    /// <summary>Tells the user to wait when the model deployment is rate limited instead of a bare server error.</summary>
    [Fact]
    public async Task Rate_limited_agent_call_tells_the_user_to_wait()
    {
        using var factory = new AppFactory(HttpStatusCode.TooManyRequests);
        using var client = factory.Client();
        await LoginAsync(client, "participant", factory.Password("participant"));
        var page = await client.GetStringAsync("/Agent");
        var response = await client.PostAsync("/Agent", Form(
            ("Question", "Question"), ("__RequestVerificationToken", Token(page))));
        Assert.Equal(HttpStatusCode.ServiceUnavailable, response.StatusCode);
        Assert.Contains("busy", await response.Content.ReadAsStringAsync());
    }

    /// <summary>Prevents secret-bearing URLs and missing hosted configuration from becoming defaults.</summary>
    [Theory]
    [InlineData(null)]
    [InlineData("http://example.invalid/container/accounts.json")]
    [InlineData("https://example.invalid/container/accounts.json?sig=private-test-marker")]
    [InlineData("https://user:password@example.invalid/container/accounts.json")]
    public void Hosted_storage_requires_an_explicit_credential_free_https_blob(string? value)
    {
        var configuration = new ConfigurationBuilder().AddInMemoryCollection(
            new Dictionary<string, string?> { ["APP_ACCOUNTS_BLOB_URI"] = value }).Build();
        Assert.Throws<InvalidOperationException>(() => HostedSettings.BlobUri(configuration, "APP_ACCOUNTS_BLOB_URI"));
    }

    private static async Task<HttpResponseMessage> LoginAsync(HttpClient client, string username, string password)
    {
        var page = await client.GetStringAsync("/Account/Login");
        return await client.PostAsync("/Account/Login", Form(
            ("Username", username), ("Password", password), ("__RequestVerificationToken", Token(page))));
    }

    private static string Token(string html)
    {
        // Razor generates hidden antiforgery inputs with attributes in this order.
        var match = Regex.Match(html, "name=\"__RequestVerificationToken\"[^>]*value=\"([^\"]+)\"");
        Assert.True(match.Success, "The application did not render an antiforgery token.");
        return WebUtility.HtmlDecode(match.Groups[1].Value);
    }

    private static FormUrlEncodedContent Form(params (string Name, string Value)[] fields) =>
        new(fields.Select(field => new KeyValuePair<string, string>(field.Name, field.Value)));

    private sealed class FixedTimeProvider(DateTimeOffset now) : TimeProvider
    {
        /// <summary>Returns the clock value selected for the lockout-expiry test.</summary>
        public override DateTimeOffset GetUtcNow() => now;
    }

    private sealed class AppFactory : WebApplicationFactory<Program>
    {
        private readonly HttpStatusCode? agentStatus;
        internal int AgentRequests { get; set; }
        internal string? AgentBody { get; set; }
        internal string RootDirectory { get; } = Path.Combine(Path.GetTempPath(), $"fbc-template-test-{Guid.NewGuid():N}");
        internal string StateDirectory => Path.Combine(RootDirectory, "state");
        internal string PrivateDirectory => Path.Combine(RootDirectory, ".private");
        internal string DataDirectory => Path.Combine(RootDirectory, "data");
        internal AccountStore Store => new(StateDirectory);

        internal AppFactory(HttpStatusCode? agentStatus = null)
        {
            this.agentStatus = agentStatus;
            AccountInitializer.InitializeAsync(Store, PrivateDirectory, new Uri("https://example.invalid/app"))
                .GetAwaiter().GetResult();
            Directory.CreateDirectory(DataDirectory);
            File.WriteAllText(Path.Combine(DataDirectory, "scenario.json"),
                """{"records":[{"planned":120,"reviewRequired":true,"details":{"source":"public fixture"}}]}""");
        }

        internal string Password(string username)
        {
            using var json = JsonDocument.Parse(
                File.ReadAllText(Path.Combine(PrivateDirectory, $"{username}-access.json")));
            return json.RootElement.GetProperty("password").GetString()!;
        }

        internal HttpClient Client() => CreateClient(new WebApplicationFactoryClientOptions
        {
            AllowAutoRedirect = false,
            BaseAddress = new Uri("https://localhost")
        });

        /// <summary>Uses isolated local files and no Azure services.</summary>
        protected override void ConfigureWebHost(IWebHostBuilder builder)
        {
            var root = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../.."));
            builder.UseContentRoot(Path.Combine(root, "src", "FbcHackApp.Web"));
            builder.UseEnvironment("Testing");
            builder.UseSetting("APP_STATE_DIRECTORY", StateDirectory);
            builder.UseSetting("APP_DATA_DIRECTORY", DataDirectory);
            if (agentStatus is not null)
            {
                builder.UseSetting("APP_FOUNDRY_PROJECT_ENDPOINT",
                    "https://example.services.ai.azure.com/api/projects/example-project");
                builder.UseSetting("APP_FOUNDRY_AGENT_NAME", "example-agent");
            }
            builder.ConfigureServices(services =>
            {
                services.Replace(ServiceDescriptor.Singleton<TokenCredential>(new TestCredential()));
                services.AddHttpClient("Foundry").ConfigurePrimaryHttpMessageHandler(
                    () => new AgentHandler(this, agentStatus ?? HttpStatusCode.Forbidden));
            });
        }

        /// <summary>Removes only this test factory's uniquely named temporary files.</summary>
        protected override void Dispose(bool disposing)
        {
            base.Dispose(disposing);
            if (disposing && Directory.Exists(RootDirectory))
                Directory.Delete(RootDirectory, recursive: true);
        }

        private sealed class TestCredential : TokenCredential
        {
            /// <summary>Returns a local fixture token without contacting a credential provider.</summary>
            public override AccessToken GetToken(TokenRequestContext requestContext, CancellationToken cancellationToken) =>
                new("test-token", DateTimeOffset.UtcNow.AddMinutes(5));

            /// <summary>Returns a local fixture token for the async adapter.</summary>
            public override ValueTask<AccessToken> GetTokenAsync(
                TokenRequestContext requestContext, CancellationToken cancellationToken) =>
                ValueTask.FromResult(GetToken(requestContext, cancellationToken));
        }

        private sealed class AgentHandler(AppFactory factory, HttpStatusCode status) : HttpMessageHandler
        {
            /// <summary>Captures the real adapter's payload and returns an explicit local HTTP fixture.</summary>
            protected override async Task<HttpResponseMessage> SendAsync(
                HttpRequestMessage request, CancellationToken cancellationToken)
            {
                factory.AgentRequests++;
                factory.AgentBody = await request.Content!.ReadAsStringAsync(cancellationToken);
                return new HttpResponseMessage(status)
                {
                    Content = new StringContent(status == HttpStatusCode.OK
                        ? """{"status":"completed","output":[{"type":"message","role":"assistant","content":[{"type":"output_text","text":"<script>literal response</script>"}]}]}"""
                        : "private upstream detail")
                };
            }
        }
    }
}
