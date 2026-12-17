# ECDW network acceptance criteria and test approach

| Field | Value |
|---|---|
| Version | 0.2 (proposed; revised for R12, R13, R17, R18, R19) |
| Date | 2026-12-17 |
| Status | Proposed. No test has been executed. |
| Applies to | Sprint 1, Dec 20–26, 2026. No scope added: the same 4 VNets, 1 storage account, 1 PE, 1 private zone, 2 test VMs. |

## 1. Principles

- Every allowed path has a paired negative test.
- A test is **Passed** only with dated, sanitized evidence of the actual result. Otherwise it is *Not run*, *Blocked* or *Failed*.
- **Control-plane evidence first:** Network Watcher effective rules, IP flow verify and next hop prove the network design without logging in to a VM. Guest (data-plane) tests prove only what control-plane tools can't: DNS answers and actual Blob access.
- No public IPs, no inbound management ports, no internet egress, at any point.

## 2. Management path to the test VMs (R13)

**Finding:** Microsoft documents that action Run Command needs outbound connectivity from the VM (TCP 443 to Azure public IP addresses) to return results; without it, scripts may run but results aren't returned ([Run Command for Linux](https://learn.microsoft.com/azure/virtual-machines/linux/run-command)). ECDW test VMs have `defaultOutboundAccess: false`, no public IP or NAT gateway, and an NSG deny-all-outbound rule. **So Run Command can't be relied on, and the design must not add egress to make it work.**

Two platform paths are unaffected by the isolation and are relied on:

- the VM agent's WireServer traffic to `168.63.129.16` (ports 80/32526), which isn't subject to NSGs, and Azure-provided DNS on the same address;
- the Instance Metadata Service (`169.254.169.254`), which is host-local.

See [What is IP address 168.63.129.16?](https://learn.microsoft.com/azure/virtual-network/what-is-ip-address-168-63-129-16).

| Option | Isolation impact | Cost / scope | Decision |
|---|---|---|---|
| A. Run Command + egress (NAT gateway or `AzureCloud` service-tag allow) | **Breaks** egress isolation (NTC-06) and the default-outbound-disabled design | NAT gateway hourly + data | **Rejected** |
| B. Azure Bastion Basic in the hub (`AzureBastionSubnet` /26 + Bastion public IP), workload NSGs allow TCP 22 **inbound only from the Bastion subnet prefix** | No workload egress; adds one narrowly scoped inbound management path | Bastion hourly + public IP; adds a hub subnet | **Alternative.** Only if John approves the added cost and scope. Not in the baseline. |
| **C. Azure Serial Console** (boot diagnostics with managed storage) | **None.** Out-of-band through the host; no NSG, route or egress change; no inbound path. | Negligible; no new network resources | **Baseline** |
| D. Network Watcher diagnostics (effective rules/routes, IP flow verify, next hop) | None (control plane) | Per-check meter with a free allowance | **Used for all network acceptance** (§4, §5) |

**Baseline requirements (C):**

- Bicep sets `diagnosticsProfile.bootDiagnostics.enabled: true` with no storage URI (managed storage).
- Each VM has a local admin user with **SSH key auth** for `sshd`, which is unreachable anyway. A **console password** is generated on Beehive, passed as a `@secure()` parameter at deploy time, stored only in John's password manager, and never committed or logged.
- Serial console must not be disabled at subscription level. Record its status; don't change it.
- The operator has *Virtual Machine Contributor* on the RG.
- **Limitation:** tests are interactive. Evidence is the reviewed, sanitized console transcript plus a screenshot, not machine-collected output.

## 3. Evidence model (R12): configuration ≠ applicability ≠ enforcement ≠ effectiveness

Each control is recorded in four **separate** columns. One column never substitutes for another.

| Column | What counts as evidence | What it does **not** show |
|---|---|---|
| **Configured** | The property in Bicep source **and** the same property read from the deployed resource (`az … show`) | That anything prevents a later change |
| **Policy-applicable** | `policy_applicability.py` output for `rg-hp-ecdw-scus-01`: class ENFORCING / AUDIT / NOT_ENFORCED / EXEMPT / EXCLUDED / OUT_OF_SCOPE (R11) | That Azure actually evaluated the resource |
| **Policy-enforced** | After deployment: Policy Insights compliance state for the ECDW resource against that assignment (`az policy state list --resource-group … --filter`, read-only). For Deny effects, *demonstrated* enforcement requires a denied request in the activity log. | A compliant state on its own doesn't prove Deny would block |
| **Validated** | A network or data test with expected vs actual result (§4–§6) | That an enterprise environment behaves the same |

**Sprint 1 position:** no deliberate non-compliant deployment is attempted, because that would be a deployment and is not approved. Deny-effect enforcement is therefore recorded as **"applicable, not demonstrated"** unless an approved preflight validation (`az deployment group validate`, which creates nothing) is run and shows the deny.

| Control | Configured | Policy-applicable | Policy-enforced | Validated |
|---|---|---|---|---|
| C-01 owner tag | RG + resource tags | From analyzer | Compliance state | Teardown S1/S3 checks |
| C-02 storage public network access disabled | `publicNetworkAccess: Disabled` | From analyzer | Compliance state; deny not demonstrated | NTC-03/04 |
| C-03 allowed regions | Bicep `@allowed` | From analyzer | Compliance state | — |
| C-05 secure transfer | `supportsHttpsTrafficOnly: true`, TLS 1.2 | From analyzer | Compliance state | NTC-08 |

## 4. NSG acceptance (R17): effective rules and IP flow verify

A source-file review (NSG-00) is necessary but not sufficient. Acceptance is based on what Azure **evaluates** for each NIC.

**Bicep requirement:** the PE subnet sets `privateEndpointNetworkPolicies: 'Enabled'` (at least `NetworkSecurityGroupEnabled`). Otherwise NSG rules aren't applied to private-endpoint traffic and NSG-04 would pass for the wrong reason.

| ID | Check | Method (read-only) | Expected |
|---|---|---|---|
| NSG-00 | Source review | Bicep traffic matrix vs NSG rules | Each allow has an ID, source, destination, port and justification. No `*`/`Internet` source on an allow. |
| NSG-01 | Effective rules, prod VM NIC | `az network nic list-effective-nsg -g <rg> -n <nic>` | Exactly the matrix allows + `deny-all-inbound` (4090) + `deny-all-outbound` (4091). Platform defaults are shown but never reached. |
| NSG-02 | Effective rules, nonprod VM NIC | same | No allow rules except platform defaults below 4090/4091 |
| NSG-03 | prod VM → PE IP TCP 443, outbound | `az network watcher test-ip-flow --vm <prod> --direction Outbound --protocol TCP --local <prodIP>:60000 --remote <peIP>:443` | **Allow**, by the named matrix rule |
| NSG-04 | nonprod VM → PE IP TCP 443, outbound | same, from nonprod | **Deny**, by `deny-all-outbound` |
| NSG-05 | nonprod VM → prod VM TCP 22 and 443, outbound | same | **Deny**, by `deny-all-outbound` |
| NSG-06 | prod VM → public IP TCP 443, outbound | same, remote = a documentation-range public address | **Deny**, by `deny-all-outbound` |
| NSG-07 | Internet → prod VM TCP 22, inbound | `--direction Inbound --remote <public>:50000 --local <prodIP>:22` | **Deny**, by `deny-all-inbound` |

**Limitation:** IP flow verify evaluates the source VM NIC's NSG rules only. It doesn't evaluate routing or the destination's NSG, so it is paired with next hop (§5) and the data tests (§6).

## 5. Routing and outbound acceptance (R19: corrected criteria)

**Correction:** the earlier criterion "no default route to the internet" was wrong. Every subnet's effective route table contains the **system default route `0.0.0.0/0` → `Internet`** unless a UDR overrides it, and Sprint 1 adds no UDRs (D-04). Isolation from the internet comes from three things instead:

1. there's no outbound connectivity method (`defaultOutboundAccess: false`; no public IP, NAT gateway or load-balancer outbound rule);
2. the NSG denies outbound traffic;
3. the measured result is checked.

Private ranges that aren't in a VNet's address space or a peer's (for example 10.0.0.0/8) appear with next hop **None** (dropped). Peering is non-transitive.

| ID | Check | Method (read-only) | Expected |
|---|---|---|---|
| RT-01 | Effective routes, prod VM NIC | `az network nic show-effective-route-table -g <rg> -n <nic>` | Own VNet prefix → `VnetLocal`; hub prefix → `VNetPeering`; PE `/32` → `InterfaceEndpoint`; `0.0.0.0/0` → `Internet` **present (expected)**; no route to the nonprod prefix |
| RT-02 | Next hop nonprod VM → prod VM IP | `az network watcher show-next-hop --vm <nonprod> --source-ip <nonprodIP> --dest-ip <prodIP>` | `None` (no path; isolation doesn't depend on the NSG alone) |
| RT-03 | Next hop prod VM → PE IP | same, from prod | `InterfaceEndpoint` (record the actual type) |
| RT-04 | Next hop prod VM → public IP | same | `Internet` (route exists; see OUT-01/02 for why traffic still can't leave) |
| OUT-01 | No outbound method exists | Resource Graph over the RG: public IPs, NAT gateways, load balancers = 0; every subnet `defaultOutboundAccess = false` | All true |
| OUT-02 | Outbound attempt fails (data plane) | Serial console: `timeout 5 bash -c '</dev/tcp/<public-ip>/443'` | Fails (timeout). NSG-06 identifies the denying rule. |
| OUT-03 | DNS still works | Serial console: `getent hosts <sa>.blob.core.windows.net` | Resolves. Azure-provided DNS via 168.63.129.16 isn't subject to NSGs by default. |

## 6. Data tests and test-blob provisioning (R18)

**Constraint:** with `publicNetworkAccess: Disabled` and `allowSharedKeyAccess: false`, Beehive can't write a blob, and no SAS or account key exists to use. All data-plane access is Entra-authenticated, over the private endpoint, from inside the lab.

**Identities and permissions (all role assignments scoped to the *container*, not the account):**

| Identity | Role | When | Why |
|---|---|---|---|
| prod VM system-assigned identity | Storage Blob Data **Contributor** | Only during seeding (minutes); deleted right after, deletion recorded | Write the single test blob |
| prod VM system-assigned identity | Storage Blob Data **Reader** | Seeding → teardown | NTC-02 positive read |
| nonprod VM system-assigned identity | Storage Blob Data **Reader** (same as prod) | Deployment → teardown | So that a failed NTC-04 is attributable to **network/DNS isolation**, not missing permissions |

Role assignments are created by the RBAC Administrator assignment from the R07 permissions model. Allow a few minutes for propagation before testing, and record the times.

**Test blob:** `hp-ecdw-test.txt`, container `ecdw-test`. Content is a synthetic, non-sensitive string (`harbor-and-pine-ecdw-test-<YYYYMMDD>`), and its SHA-256 is recorded in the test register before seeding.

**Token handling rules (serial console sessions):**

1. Run `set +o history` first, and never `set -x`.
2. Request tokens from IMDS for the resource `https://storage.azure.com/` only (audience-restricted).
3. Keep the token in a shell variable only. Never print it, write it to disk or pass it on a command line visible to other users.
4. Print only the HTTP status and the SHA-256 of the response body.
5. `unset TOKEN` and remove temporary files at the end.
6. Review the transcript before committing it. It must contain no `eyJ` (JWT) strings, and the evidence check greps for that.

```bash
set +o history
TOKEN="$(curl -s -H Metadata:true \
  'http://169.254.169.254/metadata/identity/oauth2/token?api-version=2018-02-01&resource=https://storage.azure.com/' \
  | python3 -c 'import sys,json; print(json.load(sys.stdin)["access_token"])')"
URL="https://<sa>.blob.core.windows.net/ecdw-test/hp-ecdw-test.txt"
# Seeding only (prod VM, while the Contributor assignment exists):
printf '%s' "harbor-and-pine-ecdw-test-20261221" | curl -s -o /dev/null -w 'PUT %{http_code}\n' -X PUT \
  -H "Authorization: Bearer $TOKEN" -H "x-ms-version: 2023-11-03" -H "x-ms-blob-type: BlockBlob" --data-binary @- "$URL"
# Read test (NTC-02 / NTC-04):
curl -s --max-time 10 -o /tmp/ntc -w 'GET %{http_code}\n' -H "Authorization: Bearer $TOKEN" -H "x-ms-version: 2023-11-03" "$URL"; \
  sha256sum /tmp/ntc 2>/dev/null
unset TOKEN; rm -f /tmp/ntc
```

| ID | Type | Client → target | Expected |
|---|---|---|---|
| NTC-01 | DNS (positive) | prod VM → `<sa>.blob.core.windows.net` | Private IP of the PE |
| NTC-02 | Access (positive) | prod VM → test blob | `GET 200`; SHA-256 matches the recorded value |
| NTC-03 | DNS (negative) | nonprod VM → same FQDN | Public address (no zone link on nonprod) |
| NTC-04 | Access (negative) | nonprod VM → test blob, **with Reader role** | No HTTP response (timeout: no egress). The identity layer would allow it, so the failure is a network result. |
| NTC-12 | Least privilege | prod VM → PUT after the Contributor assignment is removed | `PUT 403` (AuthorizationPermissionMismatch) |
| NTC-07 | Exposure | Resource Graph | Zero public IPs in the RG |
| NTC-08 | Configuration | `az storage account show` | `publicNetworkAccess=Disabled`, `allowSharedKeyAccess=false`, `minimumTlsVersion=TLS1_2`, `supportsHttpsTrafficOnly=true` |
| NTC-10 | Topology | `az network vnet peering list` | Only hub↔spoke pairs, all `Connected` |

## 7. Acceptance criteria by objective

| Objective | Accepted when |
|---|---|
| 1. Compilation and scope | CI green on GitHub; `what-if` lists only `rg-hp-ecdw-scus-01` resources |
| 2. Hub-and-spoke | NTC-10, RT-01 |
| 3. Isolation | NSG-01..07, RT-02, OUT-01..02, NTC-04 |
| 4. Private Blob + DNS | NTC-01, -02, -03, -08, RT-03 |
| 5. Tests | Every row above has a recorded result; unexpected results have an issue entry |
| 8. Evidence | Four-column control table (§3), test register, teardown report, cost actuals |

## 8. Evidence record format

```text
Test: NSG-04   Date/time (CT): 2026-12-22 10:15   Executed by: John (Network Watcher, Beehive CLI)
Scope: rg-hp-ecdw-scus-01 / vm-hp-nonprod-test-01
Expected: Deny by deny-all-outbound   Actual: Access=Deny, RuleName=…/deny-all-outbound
Result: Passed   Evidence: evidence/sprint-1/NSG-04.json (IDs masked)
Limitation: NSG evaluation only; routing covered by RT-02.
```
