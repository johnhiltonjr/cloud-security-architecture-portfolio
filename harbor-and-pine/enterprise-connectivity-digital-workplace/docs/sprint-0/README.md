# ECDW Sprint 0 — readiness package (Dec 17–19, 2026)

Status (Dec 17, closeout): read-only steps executed on Beehive at `2e4035d`. G1 **accepted with conditions** by John (Dec 17): baseline `2e4035d` approved for Sprint 1 offline engineering only. G2, G3, G4 (overlap), G5, G6 and G7 passed. Before deployment: the G4 public summary and the G8 decisions. Not yet demonstrated: policy enforcement, least-privilege deployment, live connectivity. See [g1-acceptance-record.md](g1-acceptance-record.md) and [decision-register.md](decision-register.md). **No Azure resource has been created, changed or deleted.** Nothing in this folder creates, changes or deletes Azure resources, and nothing changes the Azure CLI default subscription.

## Run on Beehive, in this order

| # | What | Command (from the ECDW project folder unless noted) | Output | Commit? |
|---|---|---|---|---|
| 0 | Re-verify CI pins upstream | `bash scripts/sprint0/verify-upstream-pins.sh` (works from any folder in the repo) | Terminal → paste into `evidence/2026-12-17-upstream-pin-verification.md` | Yes |
| 1 | Reproduce the compile and tests | `cd infrastructure && bicep --version && bicep build main.bicep --outfile /tmp/main.compiled.json && bicep lint main.bicep; echo "lint exit $?"; python3 validate-plan.py && python3 -m pytest -q tests` | Paste into `evidence/2026-12-17-bicep-build-static-validation.md` | Yes |
| 2 | Read-only sandbox inventory | `bash scripts/sprint0/inventory-sandbox.sh --subscription-id <authorized sub GUID> --tenant-id <tenant GUID> --expected-name sub-sandbox --out "$HOME/ecdw-private/inventory-$(date +%Y%m%dT%H%M%S)"` | Private folder (0700) outside any repo | **No** (raw) |
| 3a | Sanitize (private version, with real ranges) | `python3 scripts/sprint0/sanitize-inventory.py "$HOME/ecdw-private/inventory-<stamp>" "$HOME/ecdw-private/sanitized-<stamp>"` | Private folder (refused inside any git work tree) | **No.** Contains real network ranges. |
| 3b | Sanitize (public version, ranges withheld) | `python3 scripts/sprint0/sanitize-inventory.py "$HOME/ecdw-private/inventory-<stamp>" evidence/sandbox-inventory --public` | `evidence/sandbox-inventory/inventory-summary.md` | After review |
| 4 | Re-run plan tests against live prefixes | `P="$HOME/ecdw-private/sanitized-<stamp>/existing-prefixes.txt"; cd infrastructure && python3 validate-plan.py "$P" && ECDW_EXISTING_PREFIXES="$P" python3 -m pytest -q tests` | Terminal | Record pass/fail and prefix **count** only |
| 5 | Price the lab: planned 48 h and forgotten 730 h | `python3 scripts/sprint0/price-lab.py scripts/sprint0/cost-model.json --ceiling <USD> --forgotten-ceiling <USD> --defender-pricing ~/ecdw-private/inventory-<stamp>/defender-pricing.json > evidence/2026-12-xx-cost-estimate.md; echo "exit $?"` | `evidence/` (the report shows Defender plan tiers only; the inventory file stays private) | Yes. **Exit 0 required**: 3 = incomplete pricing, an unverified Defender plan, or a Standard plan with no cost item; 4 = ceiling exceeded. |
| 6 | Policy applicability for the planned RG (R11) | `python3 scripts/sprint0/policy_applicability.py "$HOME/ecdw-private/inventory-<stamp>" --resource-group rg-hp-ecdw-scus-01 > evidence/2026-12-xx-policy-applicability.md; echo "exit $?"` | `evidence/` (masked) | Yes, after review. Exit 3 = NEEDS REVIEW rows. |
| 7 | Teardown dry run: **before deployment (G7)**, expected to BLOCK only on `rg-ownership` with all dependency queries completing; again after deployment | `bash scripts/sprint0/teardown-ecdw.sh … ` (see RB-01) | Private folder | Report summary only |

### Inventory safeguards (step 2)

| Safeguard | Behaviour |
|---|---|
| Explicit identity | Subscription ID, tenant ID and display name are required arguments. All three, plus `state=Enabled`, are checked with `az account show --subscription <id>` **before** anything is written. A mismatch exits with code 2. |
| No default change | The script never runs `az account set`. Every call names the subscription (`--subscription`, `--scope /subscriptions/<id>`, or the Resource Graph request body). |
| Pagination | Resource Graph queries follow `$skipToken`. A result is **incomplete** if the service reports truncation without a token, the row count disagrees with `totalRecords`, or 200 pages are exceeded. |
| Completeness report | Every collection is recorded (`ok` / `failed` / `incomplete` / `not-run`) with exit code and record count in `collection-report.json`, printed at the end. Exit code 3 means incomplete. The sanitizer carries the verdict into the summary and exits 3 if the inventory is incomplete. |
| Private output | The path must be absolute, contain no `..`, have no symlinks, be outside any git work tree, and be new or empty. Its parent can't be writable by group or others. The folder is created 0700 and owner-checked; all files are 0600 (`umask 077`). Errors go to `errors/<collection>.stderr`. |

Exit codes: 0 complete · 2 refused (arguments, identity or output folder) · 3 incomplete · 1 unexpected error.

## CI

`.github/workflows/ecdw-static.yml` (static only: `contents: read`, no `id-token`, no Azure sign-in):

1. Checks the runner's Python; no third-party setup action.
2. Downloads Bicep 0.50.24 and verifies its SHA-256 with `--strict`. It also checks the reported version.
3. Builds the template.
4. Lints it. The step fails on a non-zero exit **or** any diagnostic, and the exit code is recorded as a step output.
5. Installs the hash-pinned test dependencies into a venv.
6. Runs the plan tests, then the inventory script tests (stub `az`, no Azure).

The job summary reports each step's actual outcome, and the checksum line comes from the verification step's own output.

## Documents

| Document | Purpose |
|---|---|
| [resource-group-design.md](resource-group-design.md) | Dedicated `rg-hp-ecdw-scus-01` |
| [network-acceptance-and-test-approach.md](network-acceptance-and-test-approach.md) | Acceptance criteria, tests NTC-01..11 |
| [teardown-runbook.md](teardown-runbook.md) | RB-01: fail-closed teardown with `teardown-ecdw.sh` (R09, R14) |
| [remediation-register.md](remediation-register.md) | R01–R19 findings, fixes and evidence |
| [decision-register.md](decision-register.md) | G8: D-01..D-06, R13 management path, R07 rights, RG and budget |
| [g1-acceptance-record.md](g1-acceptance-record.md) | G1: formal acceptance record for John's signature |

## Sprint 1 go/no-go (all must be true before any deployment)

- [x] Step 0 shows all pins verified (including the Bicep published digest). G2, Dec 17
- [x] GitHub Actions `ecdw-static` green on the pushed review branch (G3: run 50167599420, `2e4035d`, Dec 17)
- [ ] Steps 1–5 done (inventory **COMPLETE** Dec 17; G4 public summary still to generate); the inventory verdict is **COMPLETE**, or every failed collection is explained and accepted by John
- [x] Management-group placement and Defender plans recorded; policy applicability COMPLETE (step 6). G5, Dec 17: 0 enforcing, 36 audit rows on planned types
- [ ] Management path decided (D-05 / R13: serial console baseline, or Bastion Basic alternative approved)
- [ ] Separated role assignments (R07) created with approval, or the use of broader existing rights recorded
- [x] No candidate overlap with live prefixes. G4, Dec 17
- [ ] RG design approved (G8); [x] cost ceiling approved ($25 / $100) and the estimate within it ($3.83 / $58.32, G6, Dec 17)
- [x] Teardown dry run blocked only on `rg-ownership` before deployment. G7, Dec 17
- [ ] Decisions D-01..D-06 recorded (G8); John's written approval for the deployment window
