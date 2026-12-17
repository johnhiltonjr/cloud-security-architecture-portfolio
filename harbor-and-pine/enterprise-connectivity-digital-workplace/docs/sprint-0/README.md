# ECDW Sprint 0 — readiness package (Dec 17–19, 2026)

Status: prepared by Claude, **not yet executed against Azure**. Everything here is read-only or offline. Nothing in this folder creates, changes or deletes Azure resources.

## Run on Beehive, in this order

| # | What | Command (from this project folder) | Output goes to | Commit? |
|---|---|---|---|---|
| 1 | Reproduce the compile and tests | `cd infrastructure && bicep --version && bicep build main.bicep --outfile /tmp/main.compiled.json && bicep lint main.bicep && python3 validate-plan.py && python3 -m pytest -q tests` | Paste into `evidence/2026-12-17-bicep-build-static-validation.md` (Beehive section) | Yes |
| 2 | Read-only sandbox inventory | `bash scripts/sprint0/inventory-sandbox.sh sub-sandbox ~/ecdw-private/inventory-$(date +%Y%m%d)` | Private folder outside the repo | **No** (raw) |
| 3 | Sanitize the inventory | `python3 scripts/sprint0/sanitize-inventory.py ~/ecdw-private/inventory-YYYYMMDD evidence/sandbox-inventory` | `evidence/sandbox-inventory/` | After review |
| 4 | Re-run the plan tests against live prefixes | `cd infrastructure && python3 validate-plan.py ../evidence/sandbox-inventory/existing-prefixes.txt && python3 -m pytest -q tests` | Terminal (the pytest skip becomes a pass) | Note in evidence |
| 5 | Price the lab | `python3 scripts/sprint0/price-lab.py scripts/sprint0/cost-model.json --ceiling <approved USD> > evidence/2026-12-xx-cost-estimate.md` | `evidence/` | Yes |

Step 2 needs `az login` with access to `sub-sandbox`. Step 5 needs only internet access to `prices.azure.com` (a public API; no sign-in).

## Documents

| Document | Purpose |
|---|---|
| [resource-group-design.md](resource-group-design.md) | Dedicated `rg-hp-ecdw-scus-01`: tags, rights, budget, what stays outside |
| [network-acceptance-and-test-approach.md](network-acceptance-and-test-approach.md) | Acceptance criteria per objective, test register NTC-01..11, evidence format |
| [teardown-runbook.md](teardown-runbook.md) | RB-01: scoped deletion and verification |

## CI

`.github/workflows/ecdw-static.yml` runs on PRs and pushes that touch this project. It has read-only permissions and no Azure sign-in. It does a checksum-verified Bicep 0.50.24 build, lint (any diagnostic fails the job), the offline validator and pytest.

## Sprint 1 go/no-go (all must be true before any deployment)

- [ ] Steps 1–5 done and reviewed
- [ ] Management-group placement and applicable policy assignments recorded (inventory §1, §5)
- [ ] Defender plans recorded (inventory §6) and their cost included in step 5
- [ ] No candidate overlap with live prefixes (step 4)
- [ ] `rg-hp-ecdw-scus-01` name unused; design approved
- [ ] Cost ceiling approved and the estimate within it
- [ ] Decisions D-01..D-06 recorded
- [ ] John's written approval for the Sunday deployment window
