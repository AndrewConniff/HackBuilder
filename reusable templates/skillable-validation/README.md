# Fast Skillable contents validation

Use the reusable [Python entry point](validate.py) for any existing FBC scenario.
It calls the canonical [delivery validator](../../scripts/skillable_delivery.py), rather than duplicating its rules.
It uses Python's standard library and does not install anything, build Bicep/apps, call Azure/GitHub, or modify files.

From the repository root:

```powershell
python "reusable templates\skillable-validation\validate.py" generated-scenarios\andrew-test-bob-2
```

For another scenario, replace the final argument with its scenario directory.
The scenario must contain the instruction source folders and assembled Skillable repository under `packages`.
This template stays in FBC Builder; it does not add files to a sealed delivery package.

## Checks and output

- Both independent audience asset folders and instruction folders.
- Required challenge pages, coach Finale/guides, deployment scripts, README files, and ARM templates.
- Exact deployment manifests, supplied required parameters, inline ARM structure, and resource policy.
- The shared deployment wrapper with mandatory target parameters.
- Matching instruction copies, audience separation, unsafe paths, linked/empty files, and potential credentials.

The command prints JSON with `status`, measured `elapsedSeconds`, and either the checked scope or the actual error.
Exit code `0` means these content checks passed; exit code `1` identifies an incomplete or invalid package.
It does not repair missing files or invent successful checks.

## Boundaries

This is a fast deterministic content check, not an authoring/rewrite loop.
It does not replace the full package receipt, archive/content validation, approval guards, or publication decision.
It does not prove Azure runtime behavior or Skillable Studio import, and is not an exhaustive secret scanner.
Reuse unchanged successful compilation evidence separately; do not rebuild unchanged sources for this check.
