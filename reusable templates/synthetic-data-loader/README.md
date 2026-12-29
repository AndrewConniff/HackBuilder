# Synthetic-data loader

One standard-library Python script prepares a selected JSON/CSV fixture for the business app and Blob grounding.
No Azure SDK, emulator, Docker, credentials or account queries are needed for preparation.

```powershell
python "reusable templates\synthetic-data-loader\prepare_data.py" `
  --input "reusable templates\synthetic-data-loader\records.example.csv" `
  --output "$env:TEMP\scenario-data-new.json" --required-field workItemId
```

Use a new output filename in an existing folder. CSV becomes an array of objects with **string values**:
IDs such as `0001` stay intact. Adapt types explicitly in the scenario's own schema adapter, not by guessing.
JSON arrays, single objects and a named top-level `--collection records` are supported.
JSON text, envelope metadata, field names, numbers and supplied synthetic identities are preserved.
Required-field checks apply to the selected records; they do not strip other fields.
Malformed CSV, duplicate JSON fields, nonstandard JSON constants and missing records/required fields fail explicitly.
This is a small shape adapter, not a new schema framework or a claim that arbitrary business data is correct.

## Azure installation

Select only participant-appropriate synthetic files in the existing provisioning inventory.
Never bulk-copy an intake folder: exclude held-back data, answers, protected material and private app access files.
The loader never uploads anything. After reviewed deployment authorization, use the existing Azure CLI:

```powershell
az storage blob upload --subscription "<reviewed-subscription>" `
  --account-name "<deployed-account>" --container-name scenario-data `
  --name scenario-data.json --file "<prepared-json>" `
  --auth-mode login --overwrite false --only-show-errors
```

The command targets an existing private container, uses the operator's Entra identity and refuses replacement.
Include a replacement explicitly in the reviewed installation plan if a repair needs one.
Reuse [scoped Blob RBAC][foundation]; subscription ownership alone is not data access.
The app must read through managed identity, separately verified in Azure. Operator upload does not prove that path.
Use the app's JSON display/data adapter instead of rebuilding its UI.

Follow the [current resource policy][policy], [business-app adaptation guidance][app] and
[audience/data boundaries][workflow]. No local privacy infrastructure or cloud acceptance is simulated.

[foundation]: ../azure-foundation/README.md
[policy]: ../../.github/skills/hack-builder-workflow/references/allowed-azure-resources.md
[app]: ../dotnet-hack-app/README.md
[workflow]: ../../.github/skills/hack-builder-workflow/SKILL.md
