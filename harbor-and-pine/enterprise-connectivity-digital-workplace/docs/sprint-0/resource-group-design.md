# ECDW dedicated resource group — design

| Field | Value |
|---|---|
| Version | 0.1 (proposed) |
| Date | 2026-12-17 |
| Status | Proposed for John's approval. Not created. |
| Workstream | ECDW (Pillar I; Pillar III ownership and cost evidence) |
| Decision references | D-C1 (`sub-sandbox`), PORTFOLIO-ROADMAP.md Phase 1 amendments A1 and A2 |

## Requirements

1. ECDW resources are isolated from existing JIT, AFG and unrelated sandbox resources (A2).
2. One IaC owner: Bicep, deployed at resource-group scope only. No Terraform state touches this group.
3. Ownership, cost and expiry are visible on the resource group itself.
4. Teardown is one operation that cannot affect anything outside the group.
5. Deployment rights are no broader than the group.

## Design

| Attribute | Value | Reason |
|---|---|---|
| Name | `rg-hp-ecdw-scus-01` | Follows the existing `rg-hp-<workload>-scus-01` pattern (`rg-hp-jit-lab-scus-01`). Confirm the name is unused in the inventory. |
| Subscription | `sub-sandbox` | D-C1 |
| Region | `southcentralus` | Charter; Bicep `@allowed` already enforces it |
| Tags | `owner=<alias>`, `project=harbor-and-pine-ecdw`, `environment=lab`, `lifecycle=temporary-lab`, `managedBy=bicep`, `expiresOn=2026-12-27`, `costCenter=personal-lab` | `owner` satisfies control C-01's intent. `expiresOn` makes a forgotten group easy to find. Same tag keys as the Bicep `tags` object. |
| Created by | John, with `az group create` (runbook RB-02 step 1), not by the template | Keeps `main.bicep` at resource-group scope, so `what-if` and the deployment can't reach the subscription. Creating the group is a recorded change. |
| Deployment identity | John's own signed-in account on Beehive for Sprint 1. No CI deployment identity (A6: static-only CI). | Avoids creating a service principal or federated credential for a one-week lab |
| Least privilege (target) | Contributor on `rg-hp-ecdw-scus-01` only. Creating the private DNS zone group and the test VM role assignment also needs `Microsoft.Authorization/roleAssignments/write` **at the storage account scope**. That means Owner or User Access Administrator on the group, granted for the sprint only. | Record what is actually used. If John's account is Owner at subscription scope, say so in the evidence. Don't claim least privilege that wasn't exercised. |
| Budget | RG-scoped budget alerting at 50/80/100% of the approved ceiling, created in RB-02 step 2 | Cost guard that doesn't change subscription settings |
| Locks | None | A `CanNotDelete` lock would block teardown. Expiry and tags do the job instead. |
| Diagnostics | No Log Analytics workspace in Sprint 1. Evidence comes from CLI output, effective routes and NSG flow checks. | Avoids a recurring cost. Revisit for the Data Protection phase. |

## What stays outside the group, and why

| Item | Where | Handling |
|---|---|---|
| Network Watcher | Azure creates it automatically in `NetworkWatcherRG` when the first VNet in a region is created, if one doesn't already exist | Inventory shows whether it exists. If ECDW causes it to be created, record that, and **don't delete it** at teardown unless the inventory proves ECDW created it and John approves. |
| Defender for Cloud plans | Subscription scope | Not changed (directive §6). The test VMs inherit the plan, and the cost is included in the estimate. |
| Policy assignments | MG or subscription scope | Read only. Applicability is recorded from the inventory, not assumed. |

## Control statement vocabulary for ECDW evidence

| Term | Meaning | Example |
|---|---|---|
| Configured | Set in the Bicep source and visible in what-if or the deployed resource | `publicNetworkAccess: 'Disabled'` |
| Policy-applicable | An assignment whose scope covers the RG exists (inventory §5), with no exemption or not-scope | C-02 built-in assigned at the MG above `sub-sandbox` |
| Enforced | Applicable **and** effect is Deny/Modify **and** enforcement mode is Default | — |
| Validated | A test produced the expected result, with dated evidence | NTC-04 refused request |
| Not assessed | None of the above checked | — |
