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

    /// <summary>Gets or sets the optional dataset to send; empty sends every dataset.</summary>
    [BindProperty, StringLength(200)]
    public string? Dataset { get; set; }

    /// <summary>Gets or sets optional text that narrows table rows.</summary>
    [BindProperty, StringLength(200)]
    public string? Filter { get; set; }

    /// <summary>Gets or sets an optional single record identifier.</summary>
    [BindProperty, StringLength(200)]
    public string? RecordKey { get; set; }

    /// <summary>Gets the selectable datasets.</summary>
    public IReadOnlyList<DataSet> Datasets { get; private set; } = [];

    /// <summary>Reports configuration without implying a successful Azure connection.</summary>
    public bool IsConfigured => agent.IsConfigured;

    /// <summary>Contains only a completed assistant response, rendered as encoded plain text.</summary>
    public string? Answer { get; private set; }

    /// <summary>Lists datasets, honoring a preselected one from the workspace.</summary>
    public async Task OnGetAsync(string? dataset, CancellationToken cancellationToken)
    {
        Dataset = dataset;
        Datasets = await agent.DatasetsAsync(cancellationToken);
    }

    /// <summary>Validates input before reading data or invoking the existing agent.</summary>
    public async Task<IActionResult> OnPostAsync(CancellationToken cancellationToken)
    {
        Response.Headers.CacheControl = "no-store";
        Datasets = await agent.DatasetsAsync(cancellationToken);
        if (!IsConfigured)
        {
            Response.StatusCode = StatusCodes.Status503ServiceUnavailable;
            ModelState.AddModelError("", "Foundry is not configured. No response was generated.");
        }
        else if (!ModelState.IsValid)
            Response.StatusCode = StatusCodes.Status400BadRequest;
        else
        {
            try
            {
                var records = await agent.SelectAsync(Dataset, Filter, RecordKey, cancellationToken);
                Answer = await agent.AskAsync(Question, records, cancellationToken);
            }
            catch (SelectionException error)
            {
                Response.StatusCode = StatusCodes.Status400BadRequest;
                ModelState.AddModelError("", error.Message);
            }
            catch (HttpRequestException error) when (error.StatusCode == System.Net.HttpStatusCode.TooManyRequests)
            {
                // The model deployment is rate limited; say so instead of a bare server error.
                Response.StatusCode = StatusCodes.Status503ServiceUnavailable;
                Response.Headers.RetryAfter = "60";
                ModelState.AddModelError("", "The model is busy. Wait a minute and ask again.");
            }
            catch (NotImplementedException error)
            {
                // A lab where learners write the Foundry connection ships a stub client until they finish it.
                Response.StatusCode = StatusCodes.Status501NotImplemented;
                ModelState.AddModelError("", error.Message);
            }
        }
        return Page();
    }
}
