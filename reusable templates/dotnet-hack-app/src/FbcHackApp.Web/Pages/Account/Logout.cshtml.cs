using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.RazorPages;

namespace FbcHackApp.Web.Pages.Account;

/// <summary>Ends the current browser session through an antiforgery-protected POST.</summary>
public sealed class LogoutModel : PageModel
{
    /// <summary>Rejects logout requests that could be triggered by an ordinary link.</summary>
    public IActionResult OnGet() => StatusCode(StatusCodes.Status405MethodNotAllowed);

    /// <summary>Removes the session cookie and returns to the login page.</summary>
    public async Task<IActionResult> OnPostAsync()
    {
        await HttpContext.SignOutAsync();
        return RedirectToPage("/Account/Login");
    }
}
