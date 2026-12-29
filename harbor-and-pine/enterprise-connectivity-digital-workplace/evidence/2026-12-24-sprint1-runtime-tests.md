# Evidence: ECDW Sprint 1 runtime tests — 2026-12-24

| Field | Value |
|---|---|
| Evidence type | **Observed** (runtime, personal Azure sandbox). Synthetic data only. |
| Result | **7 of 7 tests run matched the expected result.** This is a reduced set of the Sprint 0 test plan (see "Not tested"). |
| Source commit | `fc6be50`, merged in [PR #70](https://github.com/johnhiltonjr/cloud-security-architecture-portfolio/pull/70) |
| Executed by | John, through Azure Serial Console on two test VMs |
| Deployed / removed | December 23 / December 24, 2026. The resource group was confirmed deleted. |
| Disclosure review | No subscription, tenant or principal IDs; the storage account name and raw output stay private |

## What was deployed

A hub, production, nonproduction and digital workplace network in South Central US, with the hub peered to each spoke and no spoke-to-spoke peering. One Blob storage account with public network access and shared keys disabled, reached through a private endpoint in the production spoke. One Linux test VM in production and one in nonproduction. The private DNS zone was linked to the hub and production, not to nonproduction. 22 resources and no public IP addresses.

## Results

| Test | From | Expected | Observed | What it shows | What it doesn't show |
|---|---|---|---|---|---|
| T1 DNS | Production | Private address | `10.240.1.68` through the `privatelink` name | The private zone, link and record work | Resolution from the hub or on-premises |
| T2 HTTPS path | Production | An HTTP response | `400` to an unauthenticated request | TCP 443 reaches the private endpoint | Which NSG rule matched |
| T3 Authorized read | Production | Allowed | Blob list with managed identity: `200` | Token and Storage Blob Data Reader role work | Reading blob content (the container was empty) |
| T4 Least privilege | Production | Denied | Blob write with the same identity: `403` | The Reader role can't write | The detailed error reason (not captured) |
| T5 DNS isolation | Nonproduction | Public address | Public address | Nonproduction can't resolve the private address | — |
| T6 Public path | Nonproduction | No response | No response | Nonproduction had no working path to the public endpoint | Whether the storage firewall would also deny it |
| T7 Private path | Nonproduction | No response | No response when sent directly to the private endpoint address | Nonproduction couldn't reach production's endpoint | **Which control stopped it** |

**T6 and T7 have more than one possible cause.** The nonproduction NSG denies all outbound traffic, default outbound access is disabled, and peering isn't transitive between spokes. The tests show the traffic was blocked, not which control blocked it.

## Not tested

- Network Watcher checks (IP flow verify, next hop, effective rules and routes) that would show which control decided each result
- Reading a test blob and comparing its hash, as originally planned for NTC-02
- The nonproduction identity with a Reader role, as planned for NTC-04. Only the production VM had a role.
- Hybrid DNS, firewall inspection, Azure Virtual Desktop, corporate laptop and BYOD access. These are design-only.
- Azure Policy enforcement. Policies in this subscription were audit-only ([G5](2026-12-17-g5-policy-applicability.md)).

## Deviations

| What happened | Handling |
|---|---|
| Quota for the planned VM size was 0 and an increase was denied | VM size changed to `Standard_D2als_v7`; the approved-size test was updated with it |
| The lab ran overnight; a calendar reminder was the only control | Automatic shutdown is now required before any lab that could run overnight |
| Redeploying with a new admin password had no effect, because Azure sets it only when the VM is created | Password reset on the VM. Lesson: test the outcome, not only the deployment result |
| Teardown used resource group deletion instead of the safeguarded script | Approved as a one-time exception. The group-scoped budget survived the deletion and must be checked separately |

## Cost

**$3.86** before tax for the resource group (reported December 28), against an approved ceiling of $25. The largest items were the two VMs at $1.73 each and the private endpoint at $0.22.
