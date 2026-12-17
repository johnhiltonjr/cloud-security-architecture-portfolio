# ECDW Sprint 0 — Remediation Register (R01–R19)

| Field | Value |
|---|---|
| Version | 1.0 |
| Date | 2026-12-17 (America/Chicago) |
| Status | **Candidate for independent review on Beehive.** Not pushed, merged or deployed. |
| Review baseline | `2d7b59e` (John's verified baseline) |
| Remediation commits | `691af7c` (R01–R06) → `17d60a8` (R07–R19) → final register/evidence commit (the final commit ID is in the delivery note and `git log`) |
| Pillar | I (IaC assurance, DevSecOps); III (risk, cost, evidence governance) |

Status key: **Closed–tested** = behaviour changed and covered by automated tests · **Closed–documented** = design/criteria corrected, verification happens in Sprint 1 · **Partially closed** = remaining part is listed under limitations.

| ID | Finding | Remediation | Where | Evidence | Status |
|---|---|---|---|---|---|
| R01 | `bicep lint` exit code discarded | `set +e` around capture under GitHub's `bash -e`; fail on non-zero exit **or** any diagnostic; exit code exported | `.github/workflows/ecdw-static.yml` (lint step) | Real step script under `bash -eo pipefail` with a fake bicep: clean 0 / warning 1 / error 1 / crash 137, all as expected (re-run on the final workflow) | Closed–tested |
| R02 | Summary claimed checksum verified unconditionally | Summary prints real step outcomes; checksum line driven by `checksum_verified` written only after `sha256sum --check --strict` and a version assertion | workflow (bicep + summary steps) | Correct hash → verified; tampered → exit 1, "NOT verified" | Closed–tested |
| R03 | Inventory changed CLI default; weak identity check | Required subscription ID, tenant ID, expected name; verified before any write; no `az account set`; every call subscription-explicit | `inventory-sandbox.sh` | `test_inventory.py` (no `account set` logged; ID on every call; mismatches → exit 2, nothing written); mutation caught | Closed–tested |
| R04 | Resource Graph unpaged | `$skipToken` pagination; incomplete on truncation without token, `totalRecords` mismatch, page cap | `inventory_support.py graph` | 3-page assembly; truncation, mismatch and cap tests; mutation (token ignored) → 7 failures | Closed–tested |
| R05 | No completeness report | `collection-report.json` per collection (ok/failed/incomplete/not-run, exit, records); exit 3 when incomplete; sanitizer carries the verdict and exits 3 | inventory + `sanitize-inventory.py` | 4 injected failures all reported, later collections still run, exit 3 | Closed–tested |
| R06 | Weak private output folder | Absolute, no `..`, no symlinks, outside git (checked before creation), new/empty, safe parent, 0700 verified, files 0600, hard failure | `inventory_support.py prepare-dir` | 10 tests; mutation (umask 022) caught | Closed–tested |
| R07 | Private DNS permissions conflated with RBAC rights | Corrected: DNS zone/link/zone group/PE need network write + `join` only (Contributor on RG). Role-assignment rights separated into a **conditioned RBAC Administrator** assignment at storage-account scope (assignable roles limited to Blob Data Reader/Contributor; ServicePrincipal only). Least privilege claimed only if actually used. | `resource-group-design.md` §Permissions | Design review; actual assignments recorded from inventory §7 at deploy time | Closed–documented |
| R08 | Budget limitations undocumented | Budgets are notifications only; billing latency; RG attribution gaps (Defender); deleted with RG; offer-type support; email dependency. Compensating controls listed. | `resource-group-design.md` §Budget | Design review | Closed–documented |
| R09 | External dependencies not validated before teardown | Six cross-subscription Resource Graph checks (inbound peerings, external DNS links, ECDW zone links out, external PEs, external NICs, flow logs) + foreign/untagged resources + locks | `teardown-ecdw.sh`, `teardown-runbook.md` | `test_teardown.py`: each finding blocks; dependency queries verified to omit the subscription filter (all readable subscriptions) | Closed–tested (stub); real-service KQL validation pending (L-6) |
| R10 | 48 h and 730 h costs not calculated | Every item priced for `planned` (48 h) and `forgotten` (730 h) scenarios; unit-aware quantities (hours, months, GB-months) | `price-lab.py`, `cost-model.json` | `test_price_lab.py` (quantities and totals for both scenarios) | **Partially closed**: calculator done; dollar figures need a Beehive run (L-3) |
| R11 | Weak policy applicability validation | Read-only GET of referenced definitions and initiative members; offline analyzer: MG/subscription/RG ancestry, notScopes, exemptions (expiry, member refs, resource-level → review), enforcementMode, parameterised effects through initiative parameters, resourceSelectors/overrides → review, resource-type hint; fails closed (exit 3) | `inventory_support.py policy-defs`, `policy_applicability.py`, `planned-resource-types.txt` | `test_policy_applicability.py` (9) + inventory tests for GET-only collection and failure → incomplete | Closed–tested (synthetic policy data); see L-4 |
| R12 | Enforcement evidence mixed with configuration evidence | Four separate columns: Configured / Policy-applicable / Policy-enforced / Validated. Deny recorded as "applicable, not demonstrated" unless an approved preflight validation shows it. | `network-acceptance-and-test-approach.md` §3, `resource-group-design.md` | Document review; control table template | Closed–documented |
| R13 | Run Command needs connectivity that conflicts with isolation | Run Command not relied on (it needs VM outbound to return results). Baseline: **serial console** (managed boot diagnostics, no network change). Alternative: Bastion Basic + inbound 22 from the Bastion subnet only (approval-gated). Egress options rejected. Network Watcher used for control-plane acceptance. | test-approach §2 | Microsoft documentation cited in the doc; design review | Closed–documented (L-7) |
| R14 | Teardown safeguards didn't fail closed | Dry run by default; `--execute` requires exact `--confirm-resource-group`; ECDW name pattern enforced before any Azure call; a check passes only if its query completed with zero rows; second, independent block via the query helper's own report; deletion verified | `teardown-ecdw.sh` | 24 tests; mutations (failed query treated as pass; confirmation bypass) caught | Closed–tested |
| R15 | Pricing returned success when incomplete/over ceiling | `--ceiling` required; exit 3 incomplete (any unpriced item, unit/date problem, API failure); exit 4 ceiling exceeded (planned, and optional forgotten ceiling) | `price-lab.py` | Tests for usage error, incomplete, ambiguous, API failure, both ceilings; mutation caught | Closed–tested |
| R16 | Meter units and effective dates not validated | USD + Consumption + first tier only; latest effective version per meter, future-dated rejected; `unitOfMeasure` parsed (`1 Hour`, `1/Month`, `1 GB/Month`, `100 Hours`, `10K`) and must match the model's expected base unit; multipliers normalised; meter and effective date printed | `price-lab.py` | Unit, future-date, version-selection, currency/reservation/tier tests; mutation (unit check removed) caught | Closed–tested |
| R17 | NSG acceptance relied on rule listing | Effective security rules per NIC + Network Watcher IP flow verify per traffic-matrix row (allow and deny, with the rule name); PE subnet network policies required | test-approach §4 | Criteria NSG-00..07 | Closed–documented |
| R18 | Test blob provisioning, MI permissions and token handling undefined | Container-scoped roles; seeding Contributor time-boxed and removed (NTC-12 proves downgrade); nonprod given the same Reader so NTC-04 isolates the network; IMDS token handling rules (no echo, no history, no disk, unset, transcript grep for `eyJ`) | test-approach §6 | Criteria NTC-01..04, NTC-12 | Closed–documented |
| R19 | Routing/outbound criteria wrong ("no default route") | Corrected: system `0.0.0.0/0 → Internet` is expected; isolation = no outbound method + NSG deny + measured failure; next hop `None` nonprod→prod; PE `/32` `InterfaceEndpoint` | test-approach §5 | Criteria RT-01..04, OUT-01..03 | Closed–documented |

## Unresolved limitations

| ID | Limitation | Owner | Resolution path |
|---|---|---|---|
| L-1 | Bicep published asset digest not verified from Claude's workspace (blocked) | John | `verify-upstream-pins.sh` on Beehive; it fails closed until confirmed |
| L-2 | The workflow hasn't run on GitHub-hosted runners (simulated step by step only) | John | Push the review branch after independent review |
| L-3 | No dollar figures: the Retail Prices API is blocked from Claude's workspace | John | `price-lab.py … --ceiling <USD>` on Beehive; exit 0 required |
| L-4 | Policy analyzer is static: it doesn't evaluate policy conditions against resource properties; the resource-type hint is heuristic; complex effect expressions and resource selectors go to NEEDS_REVIEW | Claude/John | Review NEEDS_REVIEW rows; enforcement evidence comes from Policy Insights after deployment (R12) |
| L-5 | All Azure CLI and Resource Graph behaviour in tests is stubbed; real output shapes and KQL haven't been exercised | John | **Pre-deployment teardown dry run** against the not-yet-created RG: expected to BLOCK only on `rg-ownership`; every dependency query must complete. That validates the KQL against the real service at no risk. |
| L-6 | Dependency search covers only subscriptions the signed-in account can read; Resource Graph can lag recent changes | John | Record subscription count; re-run the dry run immediately before execute (the script re-checks in the same run) |
| L-7 | Serial console tests are interactive and need a console password; evidence is reviewed transcripts | John | Password generated and kept in the password manager; Bastion alternative if automation is required (approval) |
| L-8 | Separated RBAC (R07) and the budget are approval-gated changes; if not made, Sprint 1 runs under existing broader rights | John | Record what was actually used |
| L-9 | Some next-hop type names and the Network Watcher meter allowance are recorded as "verify at test time" | John | Record actual values |

## Commit range

`git log --oneline 2d7b59e..` shows the remediation commits. The incremental bundle has `2d7b59e` as its only prerequisite.
