using System.Net;
using System.Text.Json;
using Azure.Core;
using Fbc.Templates.Foundry;
using Xunit;

namespace Fbc.Templates.Tests;

/// <summary>Verifies the agent HTTP contract using synthetic responses and a non-network credential.</summary>
public sealed class FoundryAgentClientTests
{
    /// <summary>Checks request routing, agent selection, token audience and assistant-only output.</summary>
    [Fact]
    public async Task SendsAgentRequestWithTheFoundryAudienceAndReturnsOnlyAssistantText()
    {
        var credential = new TestCredential();
        using var handler = new StubHandler(async request =>
        {
            Assert.Equal(HttpMethod.Post, request.Method);
            Assert.Equal("https://example.services.ai.azure.com/api/projects/test/openai/v1/responses",
                request.RequestUri!.AbsoluteUri);
            Assert.Equal("Bearer", request.Headers.Authorization!.Scheme);
            using var body = JsonDocument.Parse(await request.Content!.ReadAsStringAsync());
            Assert.Equal("Summarize synthetic work items.", body.RootElement.GetProperty("input").GetString());
            Assert.Equal("reviewer", body.RootElement.GetProperty("agent_reference").GetProperty("name").GetString());
            Assert.Equal("agent_reference",
                body.RootElement.GetProperty("agent_reference").GetProperty("type").GetString());
            return new HttpResponseMessage(HttpStatusCode.OK)
            {
                Content = new StringContent("""
                    {"status":"completed","output":[
                      {"type":"reasoning","summary":[]},
                      {"type":"message","role":"assistant","content":[
                        {"type":"output_text","text":"Review required."}]}]}
                    """)
            };
        });
        using var http = new HttpClient(handler);
        var client = Create(http, credential);
        Assert.Equal("Review required.", await client.AskAsync("Summarize synthetic work items."));
        Assert.Equal(["https://ai.azure.com/.default"], credential.Scopes);
    }

    /// <summary>Keeps authorization failures visible to the caller.</summary>
    [Fact]
    public async Task PreservesForbiddenInsteadOfReturningMockText()
    {
        using var handler = new StubHandler(_ => Task.FromResult(new HttpResponseMessage(HttpStatusCode.Forbidden)));
        using var http = new HttpClient(handler);
        var error = await Assert.ThrowsAsync<HttpRequestException>(() => Create(http).AskAsync("Review."));
        Assert.Equal(HttpStatusCode.Forbidden, error.StatusCode);
    }

    /// <summary>Prevents an incomplete or refused action from appearing successful.</summary>
    [Theory]
    [InlineData("""{"status":"incomplete","output":[]}""")]
    [InlineData("""{"status":"completed","output":[]}""")]
    [InlineData("""{"status":"completed","output":[{"type":"message","role":"assistant","content":[{"type":"refusal","refusal":"No."}]}]}""")]
    public async Task RejectsIncompleteEmptyAndRefusedResponses(string body)
    {
        using var handler = new StubHandler(_ => Task.FromResult(new HttpResponseMessage(HttpStatusCode.OK)
        {
            Content = new StringContent(body)
        }));
        using var http = new HttpClient(handler);
        await Assert.ThrowsAsync<InvalidOperationException>(() => Create(http).AskAsync("Review."));
    }

    /// <summary>Rejects unrelated hosts before authentication or HTTP execution.</summary>
    [Fact]
    public void RejectsNonProjectEndpointsBeforeRequestingAToken()
    {
        using var http = new HttpClient();
        Assert.Throws<ArgumentException>(() => new FoundryAgentClient(http, new TestCredential(),
            new Uri("https://unrelated.invalid/api/projects/test"), "reviewer"));
    }

    private static FoundryAgentClient Create(HttpClient http, TokenCredential? credential = null) =>
        new(http, credential ?? new TestCredential(),
            new Uri("https://example.services.ai.azure.com/api/projects/test/"), "reviewer");

    private sealed class StubHandler(Func<HttpRequestMessage, Task<HttpResponseMessage>> send) : HttpMessageHandler
    {
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken) =>
            send(request);
    }

    private sealed class TestCredential : TokenCredential
    {
        /// <summary>Records the requested audience for assertions.</summary>
        public string[] Scopes { get; private set; } = [];

        /// <summary>Returns a synthetic token without authenticating.</summary>
        public override AccessToken GetToken(TokenRequestContext requestContext, CancellationToken cancellationToken)
        {
            Scopes = requestContext.Scopes;
            return new AccessToken("nonsecret-http-double", DateTimeOffset.UtcNow.AddMinutes(5));
        }

        /// <summary>Returns the same synthetic token for the async client path.</summary>
        public override ValueTask<AccessToken> GetTokenAsync(TokenRequestContext requestContext,
            CancellationToken cancellationToken) => ValueTask.FromResult(GetToken(requestContext, cancellationToken));
    }
}
