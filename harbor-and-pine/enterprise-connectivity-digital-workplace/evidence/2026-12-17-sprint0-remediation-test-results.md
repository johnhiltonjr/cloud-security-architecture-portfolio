# Evidence: Sprint 0 remediation test results (R01–R19) — 2026-12-17

| Field | Value |
|---|---|
| Evidence type | Observed (static and simulated). No Azure access; all Azure CLI behaviour stubbed. |
| Executed by | Claude, isolated Linux workspace (Python 3.13; GitHub runner uses ubuntu-24.04 Python, asserted ≥ 3.10) |
| Code under test | Clean clone of commit `17d60a8` (R07–R19 code). The register/evidence commit adds documents only. |

## Workflow simulation (each `run:` block from `ecdw-static.yml`, executed under `bash --noprofile --norc -eo pipefail`)

```text
python        success                                                             | 3.13.18
bicep         success  checksum_verified=true; version=Bicep CLI version 0.50.24  | Bicep CLI version 0.50.24 (5c5b830cbb)
build         success                                                             | resources: ['Microsoft.Resources/deployments']
lint          success  exit_code=0                                                | bicep lint exit code: 0
deps          success                                                             | (--require-hashes install of 5 wheels)
plan_tests    success                                                             | 10 passed, 1 skipped
script_tests  success                                                             | 79 passed
```

## Test suites

| Suite | Result | Covers |
|---|---|---|
| `scripts/sprint0/tests/test_inventory.py` | 26 passed | R03, R04, R05, R06, R11 (GET-only definition collection) |
| `scripts/sprint0/tests/test_policy_applicability.py` | 9 passed | R11 |
| `scripts/sprint0/tests/test_price_lab.py` | 20 passed | R10, R15, R16 |
| `scripts/sprint0/tests/test_teardown.py` | 24 passed | R09, R14 |
| `infrastructure/tests/test_network_plan.py` | 10 passed, 1 skipped (live-prefix test, until the sanitized inventory is committed) | Plan rules |

## Step-level checks

| Check | Result |
|---|---|
| R01 lint step under `bash -e`, fake bicep | clean → 0; warnings-only → 1; error → 1; crash → 137 (all as expected) |
| R02 checksum step, correct vs tampered hash | verified / exit 1 + "NOT verified" |
| actionlint 1.7.12 | clean |
| shellcheck 0.12.0 `-S warning`, all shell scripts | clean |

## Mutation checks (deliberately broken code → tests must fail)

| Mutation | Caught by |
|---|---|
| Add `az account set` to the inventory | 1 test |
| Ignore `$skipToken` | 7 tests |
| `umask 022` / 0755 output folder | 1 test |
| Teardown: failed query recorded as pass | 1 test. Deletion still blocked by the query helper's own report (second fail-closed layer). |
| Teardown: skip `--confirm-resource-group` check | 2 tests |
| Pricing: ceiling not enforced | 2 tests |
| Pricing: unit check removed | 1 test |

All mutations were reverted and the files verified identical to the committed versions.

## Disclosure scan of `2d7b59e..17d60a8` (added lines)

- GUIDs: only synthetic fixtures (`11111111-…`, `aaaaaaaa-…`, `99999999-…`) and the public built-in policy definition `e56962a6-4747-49cd-b67b-bf8b01975c4c` (Allowed locations).
- JWT-like strings (`eyJ…`): 0.
- CIDRs: only fixture/documentation ranges (`10.0.0.0/16`, `10.0.0.0/8`). No real sandbox inventory or ranges.
