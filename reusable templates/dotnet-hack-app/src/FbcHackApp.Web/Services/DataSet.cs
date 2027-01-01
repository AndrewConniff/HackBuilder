using System.Text.Json;

namespace FbcHackApp.Web.Services;

/// <summary>The display shape of one dataset.</summary>
public static class DataKind
{
    /// <summary>Rows and columns with paging and record lookup.</summary>
    public const string Table = "table";

    /// <summary>A non-tabular JSON object shown as fields.</summary>
    public const string Document = "document";

    /// <summary>Plain text or Markdown.</summary>
    public const string Text = "text";

    /// <summary>A file that is listed but not parsed.</summary>
    public const string File = "file";
}

/// <summary>One participant-visible dataset parsed from a Blob, local file or queue.</summary>
public sealed record DataSet
{
    /// <summary>Gets the stable URL-safe identifier.</summary>
    public required string Id { get; init; }

    /// <summary>Gets the human-readable name.</summary>
    public required string Name { get; init; }

    /// <summary>Gets the source file or queue name.</summary>
    public required string Source { get; init; }

    /// <summary>Gets one of the <see cref="DataKind"/> values.</summary>
    public required string Kind { get; init; }

    /// <summary>Gets table column names in source order.</summary>
    public IReadOnlyList<string> Columns { get; init; } = [];

    /// <summary>Gets table rows; values are JSON-serializable.</summary>
    public IReadOnlyList<IReadOnlyDictionary<string, object?>> Rows { get; init; } = [];

    /// <summary>Gets the unique identifier column used for single-record lookup, when one exists.</summary>
    public string? KeyColumn { get; init; }

    /// <summary>Gets a non-tabular JSON value.</summary>
    public JsonElement? Document { get; init; }

    /// <summary>Gets text content.</summary>
    public string? Text { get; init; }

    /// <summary>Gets the size of an unparsed file in bytes.</summary>
    public long? Size { get; init; }

    /// <summary>Gets an explicit parsing or limit problem; the dataset has no rows when set.</summary>
    public string? Error { get; init; }
}

/// <summary>One row with its lookup key.</summary>
public sealed record DataRow(string Key, IReadOnlyDictionary<string, object?> Values);

/// <summary>One page of a searched and sorted table.</summary>
public sealed record DataPage(int Total, int Matching, int Page, int PageSize, int Pages, IReadOnlyList<DataRow> Rows);
