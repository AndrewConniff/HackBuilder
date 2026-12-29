using System.Text.Json;
using Azure;
using Azure.Storage.Blobs;
using Azure.Storage.Blobs.Models;

namespace FbcHackApp.Web.Security;

internal sealed class AccountStore
{
    private readonly string? path;
    private readonly BlobClient? blob;
    private readonly SemaphoreSlim gate = new(1, 1);

    internal AccountStore(string directory)
    {
        path = Path.Combine(directory, "accounts.json");
    }

    internal AccountStore(BlobClient blob)
    {
        this.blob = blob;
    }

    internal async Task CreateAsync(List<AppAccount> accounts)
    {
        var bytes = JsonSerializer.SerializeToUtf8Bytes(accounts);
        if (blob is not null)
        {
            await blob.UploadAsync(BinaryData.FromBytes(bytes), new BlobUploadOptions
            {
                Conditions = new BlobRequestConditions { IfNoneMatch = ETag.All }
            });
            return;
        }

        PrivateFiles.EnsureDirectory(Path.GetDirectoryName(path!)!);
        await using var file = new FileStream(path!, FileMode.CreateNew, FileAccess.Write, FileShare.None);
        await file.WriteAsync(bytes);
    }

    internal async Task<List<AppAccount>> ReadAsync()
    {
        await gate.WaitAsync();
        try
        {
            return (await LoadAsync()).Accounts;
        }
        finally
        {
            gate.Release();
        }
    }

    internal async Task<T> UpdateAsync<T>(Func<List<AppAccount>, T> update)
    {
        await gate.WaitAsync();
        try
        {
            var state = await LoadAsync();
            var result = update(state.Accounts);
            var bytes = JsonSerializer.SerializeToUtf8Bytes(state.Accounts);
            if (blob is not null)
            {
                // A competing replica must not silently overwrite another login's lockout state.
                await blob.UploadAsync(BinaryData.FromBytes(bytes), new BlobUploadOptions
                {
                    Conditions = new BlobRequestConditions { IfMatch = state.Version!.Value }
                });
            }
            else
            {
                var temporary = path + ".tmp";
                try
                {
                    await File.WriteAllBytesAsync(temporary, bytes);
                    File.Move(temporary, path!, overwrite: true);
                }
                finally
                {
                    File.Delete(temporary);
                }
            }
            return result;
        }
        finally
        {
            gate.Release();
        }
    }

    private async Task<(List<AppAccount> Accounts, ETag? Version)> LoadAsync()
    {
        byte[] bytes;
        ETag? version = null;
        if (blob is not null)
        {
            var response = await blob.DownloadContentAsync();
            bytes = response.Value.Content.ToArray();
            version = response.Value.Details.ETag;
        }
        else
        {
            if (!File.Exists(path))
                throw new InvalidOperationException("Accounts are not initialized. Run --initialize-accounts once.");
            bytes = await File.ReadAllBytesAsync(path);
        }

        var accounts = JsonSerializer.Deserialize<List<AppAccount>>(bytes)
            ?? throw new InvalidDataException("The account store contains null instead of accounts.");
        if (accounts.Count == 0
            || accounts.Any(account => string.IsNullOrWhiteSpace(account.Username)
                || string.IsNullOrWhiteSpace(account.PasswordHash)
                || string.IsNullOrWhiteSpace(account.SecurityStamp)
                || account.Role is not ("Participant" or "Coach"))
            || accounts.Select(account => account.Username).Distinct(StringComparer.OrdinalIgnoreCase).Count()
                != accounts.Count)
            throw new InvalidDataException("The account store contains invalid accounts or roles.");
        return (accounts, version);
    }
}
