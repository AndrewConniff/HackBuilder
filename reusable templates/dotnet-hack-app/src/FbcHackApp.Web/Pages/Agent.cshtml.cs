using System.ComponentModel.DataAnnotations;
using FbcHackApp.Web.Services;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.RazorPages;

namespace FbcHackApp.Web.Pages;

/// <summary>Hosts an authenticated, antiforgery-protected real-agent action.</summary>
public sealed class AgentModel(ScenarioAgent agent) : PageModel
{
    /// <summary>Gets or sets the user's bounded question; records come from the server-owned data service.</summary>
    [BindProperty, Required, StringLength(2000)]
    public string Question { get; set; } = "";

    /// <summary>Reports configuration without implying a successful Azure connection.</summary>
    public bool IsConfigured => agent.IsConfigured;

    /// <summary>Contains only a completed assistant response, rendered as encoded plain text.</summary>
    public string? Answer { get; private set; }

    /// <summary>Validates input before reading data or invoking the existing agent.</summary>
    public async Task<IActionResult> OnPostAsync(CancellationToken cancellationToken)
    {
        Response.Headers.CacheControl = "no-store";
        if (!IsConfigured)
        {
            Response.StatusCode = StatusCodes.Status503ServiceUnavailable;
            ModelState.AddModelError("", "Foundry is not configured. No response was generated.");
        }
        else if (!ModelState.IsValid)
            Response.StatusCode = StatusCodes.Status400BadRequest;
        else
            Answer = await agent.AskAsync(Question, cancellationToken);
        return Page();
    }
}
