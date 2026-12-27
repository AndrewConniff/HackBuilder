# Deployment Summary - {project-name}

Record actual deployment attempts and results here. Before deployment, describe proposed resources and
current readiness results in `deployment-review.md`; never label planned resources as deployed.
If an attempt fails or has not started, state that explicitly and list only observed resource states.

Deployment Summary Contents

- [Deployment Details](#deployment-details)
- [Deployed Resources](#deployed-resources)
- [Outputs (Expected)](#outputs-expected)

## Deployment Details

| Property              | Value                                                   |
| --------------------- | ------------------------------------------------------- |
| **Deployment Name**   | `{deployment-name}`                                     |
| **Timestamp**         | `{YYYY-MM-DD HH:MM:SS UTC}`                             |
| **Duration**          | `{Xm Ys}`                                               |
| **Subscription**      | `{subscription-name} ({subscription-id})`               |
| **Resource Group**    | `{rg-name}`                                             |
| **Region**            | `{location}`                                            |
| **Environment**       | `{environment}`                                         |
| **Deployment Method** | `azd up`                                                |
| **Status**            | Not started / Succeeded / Partial / Failed |

Record the actual provisioning, retry and application-publication commands and their results,
including failures; distinguish read-only ARM what-if from deployment.

### What-If Summary

| Change Type | Count   |
| ----------- | ------- |
| Create      | {count} |
| Modify      | {count} |
| Delete      | {count} |
| No Change   | {count} |

## Deployed Resources

| Resource Name     | Type              | SKU/Tier | Provisioning State |
| ----------------- | ----------------- | -------- | ------------------ |
| `{resource-name}` | `{resource-type}` | `{sku}`  | {observed state} |

### Resource Health Checks

| Resource          | Check              | Status  |
| ----------------- | ------------------ | ------- |
| `{resource-name}` | Provisioning state | {observed result} |
| `{resource-name}` | Endpoint reachable | {observed result} |

### Management Access Acceptance

For private workloads, apply the
[management-access contract](../../hack-builder-workflow/SKILL.md#private-workload-management-access).
For public-only workloads, explain any not-applicable checks.

| Path | Actual host and principal | Operation and timestamp | Result/evidence |
| --- | --- | --- | --- |
| Operator entry | {Bastion/VPN; VM/user} | {actual sign-in} | {observed result} |
| Private browser/CLI | {browser/CLI host; Azure user} | {data operation; safe CRUD; cleanup} | {observed result} |
| Backend/automation | {execution host; managed identity} | {publish/initialize; real agent call} | {observed result} |
| Outside-network negative | {external client; identity} | {restricted endpoint request} | {expected denial} |

Record full deployment-user access-matrix results and the private operator runbook location.
Do not treat DNS/TLS, a Run Command-only VM or an expected outside-network denial as successful human administration.

## Outputs (Expected)

| Output Name     | Value            | Description     |
| --------------- | ---------------- | --------------- |
| `{output-name}` | `{output-value}` | `{description}` |

### Cleanup Instructions

```bash
# Remove all deployed resources
azd down --force --purge
```

> [!TIP]
> Use `azd down --force --purge` to tear down all deployed resources when the demo is complete.
