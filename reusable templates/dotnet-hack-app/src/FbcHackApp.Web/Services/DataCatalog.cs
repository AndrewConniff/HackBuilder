using System.Collections.Concurrent;
using System.Globalization;
using System.Text.Json;
using Azure.Storage.Blobs;
using Azure.Storage.Queues;

namespace FbcHackApp.Web.Services;

/// <summary>A listed data file and the version used to invalidate its parsed copy.</summary>
public sealed record DataFile(string Name, string Version, long Size);

/// <summary>Lists and reads participant-visible data files.</summary>
public interface IDataSource
{
    /// <summary>Lists the files currently available.</summary>
    Task<IReadOnlyList<DataFile>> ListAsync(CancellationToken cancellationToken);

    /// <summary>Reads one listed file.</summary>
    Task<byte[]> ReadAsync(DataFile file, CancellationToken cancellationToken);
}

/// <summary>Reads the local development data folder.</summary>
public sealed class LocalDataSource(string directory) : IDataSource
{
    /// <inheritdoc />
    public Task<IReadOnlyList<DataFile>> ListAsync(CancellationToken cancellationToken)
    {
        if (!Directory.Exists(directory))
            throw new DirectoryNotFoundException("The local data folder is missing.");
        IReadOnlyList<DataFile> files = new DirectoryInfo(directory)
            .EnumerateFiles("*", SearchOption.AllDirectories)
            .Where(file => !file.Name.StartsWith('.'))
            .Select(file => new DataFile(Path.GetRelativePath(directory, file.FullName).Replace('\\', '/'),
                $"{file.LastWriteTimeUtc.Ticks}-{file.Length}", file.Length))
            .ToList();
        return Task.FromResult(files);
    }

    /// <inheritdoc />
    public Task<byte[]> ReadAsync(DataFile file, CancellationToken cancellationToken) =>
        File.ReadAllBytesAsync(Path.Combine(directory, file.Name), cancellationToken);
}

/// <summary>Reads the private Blob data container with managed identity.</summary>
public sealed class BlobDataSource(BlobContainerClient container) : IDataSource
{
    /// <inheritdoc />
    public async Task<IReadOnlyList<DataFile>> ListAsync(CancellationToken cancellationToken)
    {
        var files = new List<DataFile>();
        await foreach (var blob in container.GetBlobsAsync(cancellationToken: cancellationToken))
            files.Add(new DataFile(blob.Name, blob.Properties.ETag?.ToString() ?? "",
                blob.Properties.ContentLength ?? 0));
        return files;
    }

    /// <inheritdoc />
    public async Task<byte[]> ReadAsync(DataFile file, CancellationToken cancellationToken)
    {
        var response = await container.GetBlobClient(file.Name).DownloadContentAsync(cancellationToken);
        return response.Value.Content.ToArray();
    }
}

/// <summary>Optionally shows waiting Storage Queue messages without removing them.</summary>
public sealed class QueueDataSource(QueueClient queue)
{
    /// <summary>Peeks up to 32 messages as a table.</summary>
    public async Task<DataSet> ReadAsync(CancellationToken cancellationToken)
    {
        var messages = await queue.PeekMessagesAsync(32, cancellationToken);
        var rows = messages.Value.Select(message => (IReadOnlyDictionary<string, object?>)
            new Dictionary<string, object?>
            {
                ["messageId"] = message.MessageId,
                ["insertedOn"] = message.InsertedOn?.ToString("u", CultureInfo.InvariantCulture),
                ["body"] = message.Body.ToString(),
            }).ToList();
        return DataReaders.Table(DataReaders.Slug($"queue-{queue.Name}"), $"Queue: {queue.Name} (first 32)",
            queue.Name, ["messageId", "insertedOn", "body"], rows);
    }
}

/// <summary>Parses, caches, pages and looks up the scenario datasets.</summary>
public sealed class DataCatalog(IDataSource source, QueueDataSource? queue = null)
{
    private const long MaxFileBytes = 10 * 1024 * 1024;
    private const int MaxFiles = 200;
    private readonly ConcurrentDictionary<string, (string Version, IReadOnlyList<DataSet> Sets)> cache = new();

    /// <summary>Returns every dataset, parsing only new or changed files.</summary>
    public async Task<IReadOnlyList<DataSet>> ListAsync(CancellationToken cancellationToken = default)
    {
        var files = await source.ListAsync(cancellationToken);
        if (files.Count > MaxFiles)
            throw new InvalidOperationException($"The data source has more than {MaxFiles} files.");
        var result = new List<DataSet>();
        foreach (var file in files.OrderBy(file => file.Name, StringComparer.OrdinalIgnoreCase))
        {
            if (!cache.TryGetValue(file.Name, out var cached) || cached.Version != file.Version)
            {
                IReadOnlyList<DataSet> sets = file.Size > MaxFileBytes
                    ? [DataReaders.Failure(file.Name, "The file is larger than 10 MB. Split it before uploading.")]
                    : DataReaders.Read(file.Name, await source.ReadAsync(file, cancellationToken));
                cached = (file.Version, sets);
                cache[file.Name] = cached;
            }
            result.AddRange(cached.Sets);
        }
        foreach (var removed in cache.Keys.Except(files.Select(file => file.Name)).ToList())
            cache.TryRemove(removed, out _);
        if (queue is not null)
            result.Add(await queue.ReadAsync(cancellationToken));
        return Deduplicate(result);
    }

    /// <summary>Finds one dataset by identifier.</summary>
    public async Task<DataSet?> FindAsync(string id, CancellationToken cancellationToken = default) =>
        (await ListAsync(cancellationToken)).FirstOrDefault(set => set.Id == id);

    /// <summary>Pairs rows with their lookup keys.</summary>
    public static IEnumerable<DataRow> Keyed(DataSet set) => set.Rows.Select((row, index) => new DataRow(
        set.KeyColumn is null
            ? (index + 1).ToString(CultureInfo.InvariantCulture)
            : DataReaders.Display(row.GetValueOrDefault(set.KeyColumn)),
        row));

    /// <summary>Returns rows containing the search text in any field.</summary>
    public static IEnumerable<DataRow> Search(DataSet set, string? search)
    {
        var query = search?.Trim();
        var rows = Keyed(set);
        return string.IsNullOrEmpty(query)
            ? rows
            : rows.Where(row => row.Values.Values.Any(value =>
                DataReaders.Display(value).Contains(query, StringComparison.OrdinalIgnoreCase)));
    }

    /// <summary>Searches, sorts and pages one table.</summary>
    public static DataPage Query(DataSet set, string? search, string? sort, bool descending, int page, int pageSize)
    {
        var rows = Search(set, search).ToList();
        if (sort is not null && set.Columns.Contains(sort))
        {
            var comparer = Comparer<string>.Create(CompareValues);
            string Field(DataRow row) => DataReaders.Display(row.Values.GetValueOrDefault(sort));
            rows = (descending ? rows.OrderByDescending(Field, comparer) : rows.OrderBy(Field, comparer)).ToList();
        }
        pageSize = Math.Clamp(pageSize, 5, 100);
        var pages = Math.Max(1, (int)Math.Ceiling(rows.Count / (double)pageSize));
        page = Math.Clamp(page, 1, pages);
        return new DataPage(set.Rows.Count, rows.Count, page, pageSize, pages,
            rows.Skip((page - 1) * pageSize).Take(pageSize).ToList());
    }

    /// <summary>Looks up one record by its key column value, or its row number when there is none.</summary>
    public static DataRow? Record(DataSet set, string key) =>
        Keyed(set).FirstOrDefault(row => string.Equals(row.Key, key.Trim(), StringComparison.OrdinalIgnoreCase));

    /// <summary>Serializes rows for a bounded agent request.</summary>
    public static string Serialize(object value) => JsonSerializer.Serialize(value);

    private static int CompareValues(string? left, string? right) =>
        double.TryParse(left, NumberStyles.Float, CultureInfo.InvariantCulture, out var a)
        && double.TryParse(right, NumberStyles.Float, CultureInfo.InvariantCulture, out var b)
            ? a.CompareTo(b)
            : string.Compare(left, right, StringComparison.OrdinalIgnoreCase);

    private static List<DataSet> Deduplicate(List<DataSet> sets)
    {
        var seen = new HashSet<string>(StringComparer.Ordinal);
        return sets.Select(set =>
        {
            var id = set.Id;
            for (var copy = 2; !seen.Add(id); copy++)
                id = $"{set.Id}-{copy}";
            return id == set.Id ? set : set with { Id = id };
        }).ToList();
    }
}
