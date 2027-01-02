namespace FbcHackApp.Web.Security;

/// <summary>Stores an application account without its plaintext password.</summary>
/// <param name="Username">The login identifier.</param>
/// <param name="Role">The server-assigned application role.</param>
/// <param name="PasswordHash">The framework-generated salted password hash.</param>
/// <param name="SecurityStamp">The value that invalidates existing cookies when changed.</param>
/// <param name="FailedAttempts">The failed login count.</param>
/// <param name="LockedUntil">The end of the temporary account lockout.</param>
internal sealed record AppAccount(
    string Username,
    string Role,
    string PasswordHash,
    string SecurityStamp,
    int FailedAttempts = 0,
    DateTimeOffset? LockedUntil = null);
