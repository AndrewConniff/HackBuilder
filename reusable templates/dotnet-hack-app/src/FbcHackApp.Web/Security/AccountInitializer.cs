using System.Security.Cryptography;
using System.Text.Json;
using Microsoft.AspNetCore.Identity;

namespace FbcHackApp.Web.Security;

internal static class AccountInitializer
{
    internal static async Task InitializeAsync(AccountStore store, string privateDirectory, Uri? applicationUrl = null)
    {
        if (Directory.Exists(privateDirectory))
            throw new IOException("The private access directory already exists. Existing credentials will not be replaced.");

        PrivateFiles.EnsureDirectory(privateDirectory);
        var accounts = new List<AppAccount>();
        var hasher = new PasswordHasher<AppAccount>();
        foreach (var role in new[] { "Participant", "Coach" })
        {
            var username = role.ToLowerInvariant();
            var password = RandomNumberGenerator.GetString(
                "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789", 8);
            var account = new AppAccount(username, role, string.Empty, Guid.NewGuid().ToString("N"));
            accounts.Add(account with { PasswordHash = hasher.HashPassword(account, password) });
            await PrivateFiles.WriteNewAsync(
                Path.Combine(privateDirectory, $"{username}-access.json"),
                JsonSerializer.SerializeToUtf8Bytes(new { username, password, role }));
            var roleHelp = role == "Coach"
                ? "This account can open the coach workspace for facilitator-only features. Keep this guide with coaches."
                : "Use this account for the learner business workflow. It cannot open the coach workspace.";
            var applicationLink = applicationUrl is null
                ? "the application link supplied with your scenario instructions"
                : $"[the application]({applicationUrl.AbsoluteUri})";
            var instructions = $"""
                # {role} application access

                1. Open {applicationLink}.
                2. Sign in with the username and password below.
                3. Choose Sign out when you finish.

                - Username: `{username}`
                - Password: `{password}`

                These are demo application credentials, not your Microsoft or Azure account.
                {roleHelp}
                Keep this access guide with its intended users; do not publish it in a public repository.
                """;
            await PrivateFiles.WriteNewAsync(
                Path.Combine(privateDirectory, $"{username}-access.md"),
                System.Text.Encoding.UTF8.GetBytes(instructions));
        }

        // Keep the access files if creation fails, so a partially completed initialization is not concealed.
        await store.CreateAsync(accounts);
    }
}
