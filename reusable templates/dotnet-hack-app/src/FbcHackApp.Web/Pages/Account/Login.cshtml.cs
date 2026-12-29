using System.ComponentModel.DataAnnotations;
using System.Security.Claims;
using FbcHackApp.Web.Security;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Authentication.Cookies;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.RazorPages;

namespace FbcHackApp.Web.Pages.Account;

/// <summary>Authenticates local app accounts using the framework cookie handler.</summary>
public sealed class LoginModel : PageModel
{
    /// <summary>Gets or sets the account username.</summary>
    [BindProperty, Required, StringLength(64)]
    public string Username { get; set; } = string.Empty;

    /// <summary>Gets or sets the password submitted by the login form.</summary>
    [BindProperty, Required, StringLength(256)]
    public string Password { get; set; } = string.Empty;

    /// <summary>Gets or sets a local destination after login.</summary>
    [BindProperty(SupportsGet = true)]
    public string? ReturnUrl { get; set; }

    /// <summary>Validates credentials and signs in with server-assigned claims.</summary>
    public async Task<IActionResult> OnPostAsync()
    {
        if (!ModelState.IsValid)
        {
            Password = string.Empty;
            ModelState.Remove(nameof(Password));
            return Page();
        }
        var account = await HttpContext.RequestServices.GetRequiredService<AccountService>()
            .AuthenticateAsync(Username, Password);
        Password = string.Empty;
        ModelState.Remove(nameof(Password));
        if (account is null)
        {
            ModelState.AddModelError(string.Empty, "Sign-in failed or the account is temporarily locked.");
            return Page();
        }

        var identity = new ClaimsIdentity(
            [
                new Claim(ClaimTypes.Name, account.Username),
                new Claim(ClaimTypes.Role, account.Role),
                new Claim("security-stamp", account.SecurityStamp)
            ], CookieAuthenticationDefaults.AuthenticationScheme);
        await HttpContext.SignInAsync(
            CookieAuthenticationDefaults.AuthenticationScheme, new ClaimsPrincipal(identity));
        return LocalRedirect(Url.IsLocalUrl(ReturnUrl) ? ReturnUrl! : "/");
    }
}
