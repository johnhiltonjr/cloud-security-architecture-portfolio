# ECDW network acceptance criteria and test approach

| Field | Value |
|---|---|
| Version | 0.1 (proposed) |
| Date | 2026-12-17 |
| Status | Proposed. No test has been executed. |
| Applies to | Sprint 1, Dec 20–26, 2026 |

## Principles

- Every allowed path has a paired negative test.
- A test is **Passed** only with dated, sanitized evidence of the actual result. Otherwise it is *Not run*, *Blocked* or *Failed*.
- Test clients have no public IP and no inbound management ports. Commands run through `az vm run-command invoke`. That depends on spike S0-06; if it fails, D-05 falls back to another access method.
- Clients have no internet egress (`defaultOutboundAccess: false` + NSG deny). Authenticated storage tests get a managed-identity token from IMDS (`169.254.169.254`), which is host-local and doesn't need internet access.

## Acceptance criteria by objective

| Objective | Accepted when |
|---|---|
| 1. Compilation and scope | Pinned Bicep builds and lints with no diagnostics in CI and on Beehive. `what-if` at RG scope lists only ECDW resources in `rg-hp-ecdw-scus-01`. No change outside the group. |
| 2. Hub-and-spoke | Hub↔prod, hub↔nonprod and hub↔AVD peerings are Connected in both directions. No spoke↔spoke peering exists (NTC-10). |
| 3. Isolation | NTC-05 and NTC-06 fail as designed, and the NSG rule that denies them is identified (not only "no route"). |
| 4. Private Blob + DNS | NTC-01, NTC-02, NTC-03, NTC-04 and NTC-08 produce their expected results |
| 5. Tests | All NTC rows have a recorded result. Every unexpected result has an issue entry. |
| 8. Evidence | Test register, what-if summary, teardown proof and cost actuals committed, sanitized |

## Test register (initial)

| ID | Type | Client → target | Method | Expected |
|---|---|---|---|---|
| NTC-01 | DNS (positive) | prod VM → `<sa>.blob.core.windows.net` | `getent hosts <fqdn>` via Run Command | Private IP of the PE in `snet-pe` |
| NTC-02 | Access (positive) | prod VM → Blob via PE | IMDS token for `https://storage.azure.com/`, then `curl -H "Authorization: Bearer …" -H "x-ms-version: 2023-11-03" https://<fqdn>/<container>/<blob>` | HTTP 200 and the test blob's content |
| NTC-03 | DNS (negative) | nonprod VM → same FQDN | `getent hosts` | Public address (no private zone link on nonprod) |
| NTC-04 | Access (negative) | nonprod VM → Blob | Same `curl`, 10 s timeout | Fails: no egress path. Even with egress, public network access is disabled. |
| NTC-05 | Isolation (negative) | nonprod VM → prod VM IP and PE IP, TCP 443/22 | `timeout 5 bash -c '</dev/tcp/<ip>/443'` | Fails |
| NTC-06 | Egress (negative) | each VM → internet (TCP 443 to a public IP) | `/dev/tcp` with a timeout | Fails |
| NTC-07 | Exposure | Internet → lab | Resource Graph: public IPs in the RG | Zero public IPs |
| NTC-08 | Configuration | Storage account | `az storage account show` | `publicNetworkAccess=Disabled`, `allowSharedKeyAccess=false`, `minimumTlsVersion=TLS1_2`, `supportsHttpsTrafficOnly=true` |
| NTC-09 | Configuration | NSGs | `az network nsg rule list` | No Allow rule with source `*` or `Internet` |
| NTC-10 | Topology | Peerings | `az network vnet peering list` per VNet | Only hub↔spoke pairs, all `Connected` |
| NTC-11 | Routing (evidence only) | prod VM NIC | `az network nic show-effective-route-table` | Shows peered hub prefix. No default route to the internet. |

## Evidence record format (one per test)

```text
Test: NTC-02     Date/time (CT): 2026-12-22 10:15     Executed by: John (Run Command)
Scope: rg-hp-ecdw-scus-01 / vm-hp-prod-test-01
Expected: HTTP 200, content "harbor-and-pine-test"
Actual:   HTTP 200, content "harbor-and-pine-test"
Result:   Passed
Evidence: evidence/sprint-1/NTC-02.txt (sanitized: IPs kept, IDs masked)
Limitation: Lab only. Proves the private path from one prod client. Doesn't prove enterprise DNS behaviour.
```
