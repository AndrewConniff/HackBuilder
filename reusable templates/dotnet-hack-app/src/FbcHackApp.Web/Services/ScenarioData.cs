using System.Text.Json;
using Azure.Storage.Blobs;

namespace FbcHackApp.Web.Services;

/// <summary>Reads the participant-visible synthetic document from the selected local or Azure source.</summary>
public sealed class ScenarioData
{
    private readonly string? path;
    private readonly BlobClient? blob;

    /// <summary>Selects a local development fixture.</summary>
    public ScenarioData(string path)
    {
        this.path = path;
    }

    /// <summary>Selects the authorized hosted Blob data source.</summary>
    public ScenarioData(BlobClient blob)
    {
        this.blob = blob;
    }

    /// <summary>Reads a document without retaining a disposed JSON buffer.</summary>
    public async Task<JsonElement> ReadAsync(CancellationToken cancellationToken = default)
    {
        if (blob is not null)
        {
            var response = await blob.DownloadContentAsync(cancellationToken);
            return response.Value.Content.ToObjectFromJson<JsonElement>();
        }

        await using var file = File.OpenRead(path!);
        using var document = await JsonDocument.ParseAsync(file, cancellationToken: cancellationToken);
        return document.RootElement.Clone();
    }
}
