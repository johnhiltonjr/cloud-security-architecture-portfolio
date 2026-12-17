# ECDW Sprint 0: G1 formal acceptance record

| | |
|---|---|
| Version | 1.0 |
| Date prepared | 2026-12-17 |
| Status | **Accepted with conditions** by John Hilton Jr., December 17, 2026 |
| Accepted engineering baseline | `2e4035dc36e06ff1572bced0d492c16238f86bf9` (tooling, tests, cost model) |
| Closeout documentation | Branch `review/sprint0-closeout`: one documentation and hygiene commit on top of the baseline, with no tooling changes |
| What acceptance means | The Sprint 0 tooling and evidence are fit to support Sprint 1 **offline** engineering. It does **not** approve a deployment, a push, a merge, a role assignment or any subscription change. |

## 1. Commit chain under review

`2d7b59e` (Sprint 0 package) → `691af7c` (R01–R06) → `17d60a8` (R07–R19) → `2213535` (register and evidence) → `1dc1dd0` (acceptance corrections R02/R14/R09/G3) → `49ff494` (G2 follow-up) → `cf05a9c` (private network ranges) → `08eda79` (G6 meter corrections) → `2e4035d` (G6 DNS unit) → closeout commit.

## 2. Gate evidence

| Gate | Criterion | Result | Evidence |
|---|---|---|---|
| G1 | Independent review of the diffs and tests | **Accepted with conditions (Dec 17, 2026).** John reviewed each bundle's diff; `git diff --check` clean; Beehive tests **158 passed** at `2e4035d` | John's review notes; Beehive test runs |
| G2 | Upstream pins verified, including the Bicep published digest | **Passed**: exit 0, "All pins verified against upstream" | `evidence/2026-12-17-upstream-pin-verification.md` (Beehive output to be pasted) |
| G3 | `ecdw-static` green on GitHub | **Passed**: run `50167599420` on `review/g6-pricing` at `2e4035d`, 59 s. The closeout commits change documentation and `.gitignore` only. | GitHub Actions run 50167599420 | GitHub Actions run URL |
| G4 | Inventory COMPLETE; no candidate overlap with live prefixes | **Passed**: 15/15 collections; `validate-plan.py` against 4 private prefixes, no overlap; overlap test runs on Beehive (not skipped). **Open sub-item:** `--public` summary into `evidence/sandbox-inventory/` | Private inventory; public summary to be generated |
| G5 | Policy applicability COMPLETE or NEEDS_REVIEW explained | **Passed**: exit 0; 3 assignments, 212 rows (AUDIT 197, DISABLED 13, OUT_OF_SCOPE 2); **0 enforcing**; 0 NEEDS_REVIEW | `evidence/2026-12-17-g5-policy-applicability.md` |
| G6 | Pricing exit 0 within the approved ceilings | **Passed**: $3.83 / $25 planned; $58.32 / $100 forgotten | `evidence/2026-12-17-g6-cost-estimate.md` |
| G7 | Pre-deployment teardown dry run blocks only on `rg-ownership` | **Passed**: exit 4, only `rg-ownership` blocked, all dependency queries completed | `evidence/2026-12-17-g7-predeployment-teardown-dry-run.md` |
| G8 | Decisions recorded | **Prepared**; awaiting John's decisions (D-02 already approved) | `docs/sprint-0/decision-register.md` |

## 3. Limitations accepted with this baseline

| ID | Limitation | Status |
|---|---|---|
| L-1 | Bicep published digest | **Resolved** (G2 on Beehive) |
| L-2 | Workflow not yet run on GitHub | **Resolved** (G3 run 50167599420) |
| L-3 | No dollar figures from Claude's workspace | **Resolved** (G6 on Beehive) |
| L-4 | Policy analyzer is static | Accepted; enforcement evidence comes after deployment (R12) |
| L-5 | Azure CLI and KQL exercised only against stubs | **Resolved for query execution** (G7). Detection is proved only after deployment. |
| L-6 | Dependency search limited to authorized subscriptions; Resource Graph lag | Accepted; the dry run is re-run immediately before execute |
| L-7 | Serial Console tests are interactive | Accepted (D-05) |
| L-8 | Separated RBAC and the budget are approval-gated | Accepted; R07 recommendation (ii) records the rights actually used |
| L-9 | Some next-hop names and Network Watcher allowances to be confirmed at test time | Accepted |

## 4. Conditions attached to acceptance

1. Nothing in this repository contains real network ranges, subscription or tenant identifiers, raw inventory, or the private policy report. Disclosure scan at the closeout commit: clean (see the closeout report).
2. The G4 public summary and the G8 decisions are completed **before** Monday's deployment request.
3. Sunday (Dec 20) is offline engineering only. Deployment needs a separate written approval after `what-if`.

## 5. Approval

| | |
|---|---|
| Decision | ☐ Accepted ☒ **Accepted with conditions** ☐ Not accepted |
| Statement | "I accept engineering baseline `2e4035d` for Harbor & Pine ECDW Sprint 1 offline engineering. Acceptance is based on the completed regression testing, upstream dependency verification, hosted CI, sandbox inventory, policy applicability assessment, cost validation and predeployment teardown safeguards." |
| Conditions | (1) The outstanding public-safe inventory evidence (G4 `--public` summary) and the architecture decisions (G8) must be completed **before deployment**. (2) Policy enforcement, least-privilege deployment and live network connectivity **have not yet been demonstrated**, and must not be claimed until evidenced. (3) This acceptance **does not authorize** Azure deployment, role assignments, subscription changes or repository merges. |
| Approver | John Hilton Jr. |
| Date | December 17, 2026 |
