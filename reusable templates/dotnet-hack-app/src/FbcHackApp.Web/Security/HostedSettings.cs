namespace FbcHackApp.Web.Security;

internal static class HostedSettings
{
    internal static Uri BlobUri(IConfiguration configuration, string name) => Uri(configuration, name, 2);

    // A container or queue URI has one path segment after the storage account.
    internal static Uri ContainerUri(IConfiguration configuration, string name) => Uri(configuration, name, 1);

    private static Uri Uri(IConfiguration configuration, string name, int segments)
    {
        if (!System.Uri.TryCreate(configuration[name], UriKind.Absolute, out var uri)
            || uri.Scheme != System.Uri.UriSchemeHttps
            || !string.IsNullOrEmpty(uri.Query)
            || !string.IsNullOrEmpty(uri.Fragment)
            || !string.IsNullOrEmpty(uri.UserInfo)
            || uri.AbsolutePath.Trim('/').Split('/', StringSplitOptions.RemoveEmptyEntries).Length < segments)
            throw new InvalidOperationException($"{name} must be an HTTPS storage URI without credentials or a query.");
        return uri;
    }
}
