# Step 5: Implementation Reference - {project-name}

Implementation Reference

- [IaC Templates Location](#iac-templates-location)
- [File Structure](#file-structure)
- [Validation Status](#validation-status)
- [Resources Created](#resources-created)
- [Deployment Instructions](#deployment-instructions)
- [Key Implementation Notes](#key-implementation-notes)

## IaC Templates Location

**Code Location**: [`infra/`](./infra/)

## File Structure

```text
generated-scenarios/{project-name}/infra/
├── main.bicep              # Main orchestration template
├── main.bicepparam         # Parameter file
└── modules/
    └── {module}.bicep      # Resource modules
```

## Validation Status

| Check | Result | Details |
| ----- | ------ | ------- |
| Bicep schema compilation | Passed / Failed | {exact build command and diagnostics} |
| Creation review | Passed / Failed | {architecture, compiled policy and producer/consumer wiring evidence} |
| Authorized `what-if` | Passed / Failed / Pending / Not authorized | {actual result or installation dependency} |
| Deployed acceptance | Pending / Passed / Failed | {actual deployment evidence; never infer from compilation} |

Use the conductor's single creation review; do not add mandatory local application, mock,
script-lifecycle or duplicate lint gates. Record baseline source/version evidence and the changed
scenario-specific pieces. Reuse unchanged evidence rather than rerunning the same support checks.

## Resources Created

| Resource   | Bicep Type   | Module   |
| ---------- | ------------ | -------- |
| {resource} | {bicep-type} | {module} |

```mermaid
%%{init: {'theme':'neutral'}}%%
graph TD
    MAIN["main.bicep"] --> MOD1["{module1}"]
    MAIN --> MOD2["{module2}"]
    MOD1 --> R1["{resource1}"]
    MOD2 --> R2["{resource2}"]
    MOD2 --> R3["{resource3}"]
```

> Replace with actual module and resource names from generated Bicep.

## Deployment Instructions

```bash
# Deploy with azd
cd generated-scenarios/{project-name}
azd up
```

```bash
# Preview changes (What-If) before deploying
azd provision --preview
```

## Key Implementation Notes

| Note                                                 | Impact             | Reference     |
| ---------------------------------------------------- | ------------------ | ------------- |
| Unique suffix via `uniqueString(resourceGroup().id)` | All resource names | main.bicep    |
| {additional note}                                    | {impact area}      | {module/file} |

Reuse the canonical Storage/viewer/managed-identity/monitoring baseline. Store JSON/CSV/tabular
files in private Blob containers; use Key Vault only for genuine secrets and ordinary settings for
nonsecrets. Document producer outputs, consuming settings and their installation order, including
the real image before the first viewer revision and Foundry parent identity before project creation.
Keep paths, effective access, logging ingestion and agent behavior pending until deployed.

```bicep
var uniqueSuffix = uniqueString(resourceGroup().id)
// Example: {resource-prefix}-{suffix}
```

{additional-implementation-notes}

---
