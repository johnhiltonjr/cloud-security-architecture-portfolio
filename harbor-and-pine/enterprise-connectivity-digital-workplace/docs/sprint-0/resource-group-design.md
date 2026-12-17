# ECDW dedicated resource group — design

| Field | Value |
|---|---|
| Version | 0.2 (proposed; revised for R07, R08) |
| Date | 2026-12-17 |
| Status | Proposed for John's approval. Not created. |
| Workstream | ECDW (Pillar I; Pillar III ownership and cost evidence) |
| Decision references | D-C1 (`sub-sandbox`), PORTFOLIO-ROADMAP.md Phase 1 amendments A1 and A2 |

## Requirements

1. ECDW resources are isolated from existing JIT, AFG and unrelated sandbox resources (A2).
2. One IaC owner: Bicep, deployed at resource-group scope only. No Terraform state touches this group.
3. Ownership, cost and expiry are visible on the resource group itself.
4. Teardown is one operation that can't affect anything outside the group (RB-01, `teardown-ecdw.sh`).
5. Deployment rights are no broader than the group, and **the right to grant access is separate from the right to build** (R07).

## Design

| Attribute | Value | Reason |
|---|---|---|
| Name | `rg-hp-ecdw-scus-01` (teardown refuses any name not matching `rg-hp-ecdw-*`) | Existing `rg-hp-<workload>-scus-01` pattern |
| Subscription | `sub-sandbox` | D-C1 |
| Region | `southcentralus` | Charter; Bicep `@allowed` enforces it |
| Tags | `owner`, `project=harbor-and-pine-ecdw`, `environment=lab`, `lifecycle=temporary-lab`, `managedBy=bicep`, `expiresOn=2026-12-27`, `costCenter=personal-lab` | Teardown checks `project`, `managedBy`, `lifecycle`. **Every resource the template creates must carry `project`, including OS disks and NICs**; teardown blocks on untagged resources. |
| Created by | John, with `az group create … --subscription <id>` (RB-02 step 1), not by the template | Keeps the template and `what-if` at RG scope |
| Locks | None | A lock would block teardown; expiry, tags and the teardown safeguards cover the risk |
| Diagnostics | No Log Analytics workspace in Sprint 1 | Avoids recurring cost |

## Permissions model (R07): building is separate from granting access

The earlier draft wrongly said that private DNS zone groups need role-assignment rights. **They don't.** Private DNS is ordinary network write and join permissions. The only role-assignment write in Sprint 1 is giving the prod test VM's managed identity data access to the test container (R18).

| Activity | Permissions actually needed | Granted through | Scope | Duration |
|---|---|---|---|---|
| Create VNets, subnets, NSGs, peerings (hub↔spoke, same RG) | `Microsoft.Network/virtualNetworks/*`, `…/networkSecurityGroups/*`, `…/virtualNetworkPeerings/write`, `…/subnets/join/action` | **Contributor** (or Network Contributor + Storage Account Contributor + Virtual Machine Contributor) | `rg-hp-ecdw-scus-01` | Sprint |
| Create the private DNS zone, VNet links, PE and **DNS zone group** | `Microsoft.Network/privateDnsZones/*`, `…/privateDnsZones/join/action` (zone group writes records), `…/privateEndpoints/write`, `Microsoft.Storage/storageAccounts/PrivateEndpointConnectionsApproval/action` (auto-approval, same owner) | Same Contributor assignment (no RBAC rights involved) | RG | Sprint |
| Create storage account and container, VMs, NICs, disks | Resource write actions | Same Contributor assignment | RG | Sprint |
| **Assign data-plane roles to the test VM identities** | `Microsoft.Authorization/roleAssignments/write` (and `/delete` for the seeding cleanup) | **Role Based Access Control Administrator** with a **condition** that restricts assignable roles to *Storage Blob Data Reader* and *Storage Blob Data Contributor*, and principal type to *ServicePrincipal* | The **storage account** only (not the RG, not the subscription) | Created just before deployment; removed at teardown with the account. Recorded with timestamps. |
| Run tests | `Microsoft.Compute/virtualMachines/*` read, serial console access (R13), Network Watcher read and diagnostics (`ipFlowVerify`, `nextHop`, `securityGroupView`/effective rules) | **Virtual Machine Contributor** (serial console) + **Network Contributor** or a custom "diagnostics reader" role | RG (Network Watcher diagnostics need the watcher scope as well) | Test window |
| Teardown | `Microsoft.Resources/subscriptions/resourceGroups/delete` | Contributor on the RG is enough; no subscription-wide right is used | RG | Teardown |

**What the evidence must say:** if John's signed-in account is actually Owner at subscription scope, Sprint 1 *exercises* Owner, whatever the table says. The model above is the target. The evidence records which assignments existed (inventory §7) and whether the separated roles were created. **Least privilege is claimed only if the deployment ran under the separated assignments.** Creating the separated assignments is itself a role-assignment change and needs John's approval (it is not a subscription-wide change: the scopes are the RG and the storage account).

## Budget (R08): what an Azure budget does and doesn't do

An RG-scoped budget with alerts at 50/80/100% of the approved ceiling (RB-02 step 2) is still recommended, but it is **a notification, not a control**:

| Limitation | Consequence for Sprint 1 | Compensating control |
|---|---|---|
| Budgets don't stop or cap spending; they send alerts (optionally triggering an action group). No resource is stopped automatically. | A forgotten teardown keeps billing until someone acts (forgotten scenario = 730 h in `cost-model.json`). | `expiresOn` tag; teardown scheduled for Dec 22; a calendar reminder; daily check during the sprint |
| Cost data reaches Cost Management with a delay (typically hours, sometimes a day or more), and budget evaluation runs on that delayed data | A 48-hour lab can finish before any alert fires; alerts are useful only for the forgotten scenario | Check cost actuals after teardown (Dec 28–29), not during the window |
| An RG-scoped budget sees only charges attributed to that RG | Charges billed at subscription level or attributed elsewhere (possibly the Defender plan, Network Watcher) can be missed | Also review the subscription's cost view for the sprint dates; Defender is priced separately in the estimate |
| An RG-scoped budget is deleted when the RG is deleted | No post-teardown alerting from it | Cost actuals check above |
| Budget support depends on the subscription's offer type; creation can fail on some offers | The budget step can't be assumed | If creation fails, record it and rely on the compensating controls; don't change subscription-wide settings |
| Alerts go to email recipients configured on the budget | An unwatched mailbox means no alert | Use an address John reads daily |

## What stays outside the group, and why

| Item | Where | Handling |
|---|---|---|
| Network Watcher | `NetworkWatcherRG`, created automatically per region if missing | Inventory records whether it exists. Never deleted by ECDW teardown (teardown only ever deletes `rg-hp-ecdw-*`). |
| Flow logs (none planned) | Network Watcher's group | Teardown blocks if any flow log targets ECDW resources (R09) |
| Defender for Cloud plans | Subscription | Not changed (directive). Cost included in the estimate. |
| Policy assignments | MG or subscription | Read only. Applicability from `policy_applicability.py` (R11). |

## Control-statement vocabulary (R12)

See `network-acceptance-and-test-approach.md` § Evidence model. Configuration evidence, policy applicability, policy enforcement and validated effectiveness are recorded in **separate columns** and never substitute for one another.
