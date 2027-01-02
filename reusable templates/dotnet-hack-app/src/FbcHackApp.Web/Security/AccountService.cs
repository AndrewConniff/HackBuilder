using System.Security.Cryptography;
using Microsoft.AspNetCore.Identity;

namespace FbcHackApp.Web.Security;

internal sealed class AccountService(
    AccountStore store, IPasswordHasher<AppAccount> hasher, TimeProvider time)
{
    private readonly AppAccount dummy = new("unknown", "Participant", string.Empty, string.Empty);
    private readonly string dummyHash = hasher.HashPassword(
        new AppAccount("unknown", "Participant", string.Empty, string.Empty),
        Convert.ToBase64String(RandomNumberGenerator.GetBytes(32)));

    internal Task<AppAccount?> AuthenticateAsync(string username, string password)
    {
        return store.UpdateAsync<AppAccount?>(accounts =>
        {
            var index = accounts.FindIndex(account =>
                string.Equals(account.Username, username, StringComparison.OrdinalIgnoreCase));
            var account = index < 0 ? dummy : accounts[index];
            var verified = hasher.VerifyHashedPassword(
                account, index < 0 ? dummyHash : account.PasswordHash, password);
            if (index < 0 || account.LockedUntil > time.GetUtcNow())
                return null;
            if (verified == PasswordVerificationResult.Failed)
            {
                var failures = account.LockedUntil is not null ? 1 : account.FailedAttempts + 1;
                accounts[index] = account with
                {
                    FailedAttempts = failures,
                    LockedUntil = failures >= 5 ? time.GetUtcNow().AddMinutes(5) : null
                };
                return null;
            }

            var accepted = account with
            {
                FailedAttempts = 0,
                LockedUntil = null,
                PasswordHash = verified == PasswordVerificationResult.SuccessRehashNeeded
                    ? hasher.HashPassword(account, password) : account.PasswordHash
            };
            accounts[index] = accepted;
            return accepted;
        });
    }
}
