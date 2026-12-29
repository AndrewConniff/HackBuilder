using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text.Json;
using System.Text.RegularExpressions;
using Azure.Core;

namespace Fbc.Templates.Foundry;

/// <summary>Canonical single-turn adapter shared by the app and standalone invocation component.</summary>
public sealed class FoundryAgentClient
{
    private readonly HttpClient httpClient;
    private readonly TokenCredential credential;
    private readonly Uri responseEndpoint;
    private readonly string agentName;

    /// <summary>Creates a single-turn client for an existing public-cloud Foundry project and named agent.</summary>
    public FoundryAgentClient(HttpClient httpClient, TokenCredential credential, Uri projectEndpoint, string agentName)
    {
        ArgumentNullException.ThrowIfNull(httpClient);
        ArgumentNullException.ThrowIfNull(credential);
        ArgumentNullException.ThrowIfNull(projectEndpoint);
        ArgumentException.ThrowIfNullOrWhiteSpace(agentName);
        if (!projectEndpoint.IsAbsoluteUri || projectEndpoint.Scheme != Uri.UriSchemeHttps
            || !projectEndpoint.Host.EndsWith(".services.ai.azure.com", StringComparison.OrdinalIgnoreCase)
            || !projectEndpoint.IsDefaultPort || projectEndpoint.UserInfo.Length != 0
            || projectEndpoint.Query.Length != 0 || projectEndpoint.Fragment.Length != 0
            || !Regex.IsMatch(projectEndpoint.AbsolutePath, @"^/api/projects/[^/]+/?$"))
        {
            throw new ArgumentException("Use the HTTPS Foundry project endpoint, without a query or credentials.",
                nameof(projectEndpoint));
        }

        this.httpClient = httpClient;
        this.credential = credential;
        this.agentName = agentName;
        responseEndpoint = new Uri($"{projectEndpoint.AbsoluteUri.TrimEnd('/')}/openai/v1/responses");
    }

    /// <summary>Returns completed assistant text; HTTP, authentication and incomplete responses fail explicitly.</summary>
    public async Task<string> AskAsync(string input, CancellationToken cancellationToken = default)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(input);
        var token = await credential.GetTokenAsync(
            new TokenRequestContext(["https://ai.azure.com/.default"]), cancellationToken);
        using var request = new HttpRequestMessage(HttpMethod.Post, responseEndpoint);
        request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", token.Token);
        request.Content = JsonContent.Create(new
        {
            input,
            agent_reference = new { name = agentName, type = "agent_reference" }
        });
        using var response = await httpClient.SendAsync(request, HttpCompletionOption.ResponseHeadersRead,
            cancellationToken);
        response.EnsureSuccessStatusCode();
        await using var stream = await response.Content.ReadAsStreamAsync(cancellationToken);
        using var document = await JsonDocument.ParseAsync(stream, cancellationToken: cancellationToken);
        var root = document.RootElement;
        if (!root.TryGetProperty("status", out var status) || status.GetString() != "completed")
        {
            throw new InvalidOperationException("Foundry did not return a completed response.");
        }

        var parts = new List<string>();
        foreach (var item in root.GetProperty("output").EnumerateArray())
        {
            if (item.GetProperty("type").GetString() != "message"
                || item.GetProperty("role").GetString() != "assistant")
            {
                continue;
            }

            foreach (var content in item.GetProperty("content").EnumerateArray())
            {
                if (content.GetProperty("type").GetString() == "output_text"
                    && content.GetProperty("text").GetString() is { } text
                    && !string.IsNullOrWhiteSpace(text))
                {
                    parts.Add(text);
                }
            }
        }

        return parts.Count > 0
            ? string.Join(Environment.NewLine, parts)
            : throw new InvalidOperationException("Foundry returned no assistant text; inspect the authorized service trace.");
    }
}
