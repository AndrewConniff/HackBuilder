using System.Globalization;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using ExcelDataReader;
using Microsoft.VisualBasic.FileIO;

namespace FbcHackApp.Web.Services;

/// <summary>Turns supported files into datasets without guessing types for text formats.</summary>
public static partial class DataReaders
{
    /// <summary>Largest table kept in memory on the small container size.</summary>
    public const int MaxRows = 50_000;

    static DataReaders() => Encoding.RegisterProvider(CodePagesEncodingProvider.Instance);

    /// <summary>Parses one file; malformed or oversized content becomes an explicit dataset error.</summary>
    public static IReadOnlyList<DataSet> Read(string name, byte[] content)
    {
        var extension = Path.GetExtension(name).ToLowerInvariant();
        try
        {
            return extension switch
            {
                ".json" => Json(name, content),
                ".jsonl" or ".ndjson" => JsonLines(name, content),
                ".csv" => Delimited(name, content, [',', ';', '|', '\t']),
                ".tsv" => Delimited(name, content, ['\t']),
                ".xlsx" or ".xlsm" or ".xlsb" or ".xls" => Workbook(name, content),
                ".md" or ".txt" or ".log" =>
                    [new DataSet { Id = Slug(name), Name = name, Source = name, Kind = DataKind.Text,
                                   Text = Decode(content) }],
                _ => [new DataSet { Id = Slug(name), Name = name, Source = name, Kind = DataKind.File,
                                    Size = content.LongLength }],
            };
        }
        catch (Exception error) when (error is JsonException or InvalidDataException or FormatException
            or ArgumentException or NotSupportedException or ExcelDataReader.Exceptions.ExcelReaderException)
        {
            return [Failure(name, error is InvalidDataException ? error.Message : "The file could not be parsed.")];
        }
    }

    /// <summary>Creates the explicit error form of a dataset.</summary>
    public static DataSet Failure(string name, string message) =>
        new() { Id = Slug(name), Name = name, Source = name, Kind = DataKind.File, Error = message };

    /// <summary>Creates a URL-safe identifier.</summary>
    public static string Slug(string value)
    {
        var slug = Unsafe().Replace(value.ToLowerInvariant(), "-").Trim('-');
        return slug.Length > 0 ? slug : "dataset";
    }

    /// <summary>Builds a table and selects a unique identifier column when one exists.</summary>
    public static DataSet Table(string id, string name, string source, IReadOnlyList<string> columns,
        IReadOnlyList<IReadOnlyDictionary<string, object?>> rows)
    {
        if (rows.Count > MaxRows)
            return Failure(name, $"The table has more than {MaxRows:N0} rows. Split the file before uploading.")
                with { Id = id, Source = source };
        return new DataSet
        {
            Id = id, Name = name, Source = source, Kind = DataKind.Table, Columns = columns, Rows = rows,
            KeyColumn = KeyColumn(columns, rows),
        };
    }

    /// <summary>Formats a cell the same way for search, sort and lookup.</summary>
    public static string Display(object? value) => value switch
    {
        null => "",
        JsonElement { ValueKind: JsonValueKind.Null } => "",
        JsonElement { ValueKind: JsonValueKind.String } element => element.GetString() ?? "",
        JsonElement element => element.GetRawText(),
        IFormattable formattable => formattable.ToString(null, CultureInfo.InvariantCulture),
        _ => value.ToString() ?? "",
    };

    private static string? KeyColumn(IReadOnlyList<string> columns,
        IReadOnlyList<IReadOnlyDictionary<string, object?>> rows)
    {
        bool Unique(string column)
        {
            var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            return rows.Count > 0 && rows.All(row =>
                Display(row.GetValueOrDefault(column)) is { Length: > 0 } value && seen.Add(value));
        }

        var candidates = columns.Where(column => column.Equals("id", StringComparison.OrdinalIgnoreCase))
            .Concat(columns.Where(column => IdentifierName().IsMatch(column)));
        // A table with no id-like column (for example red_item_type) still leads with its natural key.
        return candidates.FirstOrDefault(Unique) ?? columns.Take(1).FirstOrDefault(Unique);
    }

    private static string Decode(byte[] content)
    {
        using var reader = new StreamReader(new MemoryStream(content), Encoding.UTF8, true);
        return reader.ReadToEnd();
    }

    private static List<DataSet> Json(string name, byte[] content)
    {
        using var document = JsonDocument.Parse(Decode(content));
        var root = document.RootElement.Clone();
        var label = Path.GetFileNameWithoutExtension(name);
        if (root.ValueKind == JsonValueKind.Array)
            return [FromElements(Slug(name), label, name, root)];
        if (root.ValueKind != JsonValueKind.Object)
            return [new DataSet { Id = Slug(name), Name = label, Source = name, Kind = DataKind.Document,
                                  Document = root }];

        var result = new List<DataSet>();
        var remaining = new Dictionary<string, JsonElement>();
        foreach (var property in root.EnumerateObject())
        {
            if (property.Value.ValueKind == JsonValueKind.Array && property.Value.GetArrayLength() > 0
                && property.Value.EnumerateArray().All(item => item.ValueKind == JsonValueKind.Object))
                result.Add(FromElements(Slug($"{name}-{property.Name}"), $"{label}: {property.Name}", name,
                    property.Value));
            else
                remaining[property.Name] = property.Value;
        }
        if (remaining.Count > 0 || result.Count == 0)
            result.Add(new DataSet { Id = Slug(name), Name = label, Source = name, Kind = DataKind.Document,
                                     Document = JsonSerializer.SerializeToElement(remaining) });
        return result;
    }

    private static List<DataSet> JsonLines(string name, byte[] content)
    {
        var items = Decode(content).Split('\n', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
            .Select(line =>
            {
                using var document = JsonDocument.Parse(line);
                return document.RootElement.Clone();
            }).ToList();
        return [FromElements(Slug(name), Path.GetFileNameWithoutExtension(name), name,
            JsonSerializer.SerializeToElement(items))];
    }

    private static DataSet FromElements(string id, string label, string source, JsonElement array)
    {
        var columns = new List<string>();
        var known = new HashSet<string>(StringComparer.Ordinal);
        var rows = new List<IReadOnlyDictionary<string, object?>>();
        foreach (var item in array.EnumerateArray())
        {
            var row = new Dictionary<string, object?>(StringComparer.Ordinal);
            if (item.ValueKind == JsonValueKind.Object)
                foreach (var property in item.EnumerateObject())
                    row[property.Name] = property.Value;
            else
                row["value"] = item;
            foreach (var column in row.Keys)
                if (known.Add(column))
                    columns.Add(column);
            rows.Add(row);
        }
        return Table(id, label, source, columns, rows);
    }

    private static List<DataSet> Delimited(string name, byte[] content, char[] separators)
    {
        var text = Decode(content);
        var header = text.Split('\n', 2)[0];
        var separator = separators.MaxBy(candidate => header.Count(character => character == candidate));
        using var parser = new TextFieldParser(new StringReader(text))
        {
            TextFieldType = FieldType.Delimited, HasFieldsEnclosedInQuotes = true, TrimWhiteSpace = false,
        };
        parser.SetDelimiters(separator.ToString());
        List<string>? columns = null;
        var rows = new List<IReadOnlyDictionary<string, object?>>();
        while (!parser.EndOfData && rows.Count <= MaxRows)
        {
            string[] values;
            try
            {
                values = parser.ReadFields() ?? [];
            }
            catch (MalformedLineException)
            {
                throw new InvalidDataException($"Line {parser.ErrorLineNumber} has unbalanced quotes.");
            }
            if (columns is null)
                columns = Headers(values);
            else if (values.Length != columns.Count)
                throw new InvalidDataException($"A row has {values.Length} values but the header has {columns.Count}.");
            else
                rows.Add(columns.Select((column, index) => (column, (object?)values[index]))
                    .ToDictionary(pair => pair.column, pair => pair.Item2, StringComparer.Ordinal));
        }
        return [Table(Slug(name), Path.GetFileNameWithoutExtension(name), name, columns ?? [], rows)];
    }

    private static List<DataSet> Workbook(string name, byte[] content)
    {
        using var stream = new MemoryStream(content);
        using var reader = ExcelReaderFactory.CreateReader(stream);
        var label = Path.GetFileNameWithoutExtension(name);
        var result = new List<DataSet>();
        do
        {
            var sheet = reader.Name;
            result.Add(ReadSheet(Slug($"{name}-{sheet}"), $"{label}: {sheet}", name, reader));
        }
        while (reader.NextResult());
        return result;
    }

    private static DataSet ReadSheet(string id, string label, string source, IExcelDataReader reader)
    {
        List<string>? columns = null;
        var rows = new List<IReadOnlyDictionary<string, object?>>();
        while (reader.Read())
        {
            var values = Enumerable.Range(0, reader.FieldCount).Select(index => Cell(reader, index)).ToArray();
            if (values.All(value => value is null or ""))
                continue;
            if (columns is null)
            {
                columns = Headers(values);
                continue;
            }
            var row = new Dictionary<string, object?>(StringComparer.Ordinal);
            for (var index = 0; index < columns.Count; index++)
                row[columns[index]] = index < values.Length ? values[index] : null;
            rows.Add(row);
            if (rows.Count > MaxRows)
                break;
        }
        return Table(id, label, source, columns ?? [], rows);
    }

    private static object? Cell(IExcelDataReader reader, int index) => reader.GetValue(index) switch
    {
        DateTime date => date.ToString(date.TimeOfDay == TimeSpan.Zero ? "yyyy-MM-dd" : "yyyy-MM-dd'T'HH:mm:ss",
            CultureInfo.InvariantCulture),
        TimeSpan time => time.ToString("c", CultureInfo.InvariantCulture),
        var value => value,
    };

    private static List<string> Headers(object?[] values)
    {
        var headers = new List<string>();
        for (var index = 0; index < values.Length; index++)
        {
            var header = Display(values[index]).Trim();
            if (header.Length == 0)
                header = $"Column {index + 1}";
            var unique = header;
            for (var copy = 2; headers.Contains(unique, StringComparer.OrdinalIgnoreCase); copy++)
                unique = $"{header} ({copy})";
            headers.Add(unique);
        }
        return headers;
    }

    [GeneratedRegex("[^a-z0-9]+")]
    private static partial Regex Unsafe();

    // Matches id-like names such as orderId, order_id, OrderID, SKU or "Order Number" without matching "paid".
    [GeneratedRegex(@"(?:[a-z]I[dD]|[_ -](?i:id|number|code|key)|(?:Number|Code|Key)|^(?i:sku))$")]
    private static partial Regex IdentifierName();
}
