namespace FbcHackApp.Web.Security;

internal static class HostedSettings
{
    internal static Uri BlobUri(IConfiguration configuration, string name)
    {
        if (!Uri.TryCreate(configuration[name], UriKind.Absolute, out var uri)
            || uri.Scheme != Uri.UriSchemeHttps
            || !string.IsNullOrEmpty(uri.Query)
            || !string.IsNullOrEmpty(uri.Fragment)
            || !string.IsNullOrEmpty(uri.UserInfo)
            || uri.AbsolutePath.Trim('/').Split('/').Length < 2)
            throw new InvalidOperationException($"{name} must be an HTTPS blob URI without credentials or a query.");
        return uri;
    }
}
