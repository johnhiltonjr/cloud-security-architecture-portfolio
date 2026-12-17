# G5 evidence: policy applicability for `rg-hp-ecdw-scus-01` (static analysis)

| | |
|---|---|
| Gate | G5 (policy applicability). **Passed**: exit 0 (COMPLETE); class totals reviewed by John on Beehive, Dec 17 |
| Executed by | John, on Beehive, 2026-12-17 (after the COMPLETE inventory `inventory-20261217T205357`) |
| Tool | `scripts/sprint0/policy_applicability.py <private inventory> --resource-group rg-hp-ecdw-scus-01` |
| Exit code | **0**: every assignment resolved; no NEEDS_REVIEW rows |
| Inputs | 3 policy assignments, 213 policy definitions, 0 exemptions (inventory collections, all `ok`) |
| What is published | The class counts and the Result line only. The full report stays private: it lists assignment names and scopes, which are masked but still describe the subscription's policy estate. |

## Summary (aggregated by John on Beehive from the private report)

| Measure | Value |
|---|---|
| Unique assignments | 3 |
| Rows (assignment × member policy) | 212 |
| AUDIT | 197 |
| DISABLED | 13 |
| OUT_OF_SCOPE | 2 |
| ENFORCING (Deny / Modify / DeployIfNotExists / Append) | **0**: John's filter for these effects returned no rows |
| NEEDS_REVIEW | 0 |
| Rows whose resource types match the planned ECDW types (heuristic) | AUDIT 36, DISABLED 3 |

## Conclusions for the control table

- **No policy in scope of `sub-sandbox` can block or modify an ECDW deployment.** Nothing enforces C-02, C-03 or C-05 in this subscription. Those controls are **configured in Bicep** (C-03 also through `@allowed`), and at most **audited** by policy.
- 36 audit rows touch planned resource types. After deployment, their compliance state (Policy Insights) is the only policy evidence available, and it shows *evaluation*, not enforcement.
- The 13 DISABLED rows are assignments or members with the effect turned off; they produce no evidence.
- This is consistent with consolidation decision D-C1: ECDW in `sub-sandbox` claims *configured* and *validated*, not *policy-enforced*.

## How to read this (R12 evidence model)

- This is **applicability**: which assignments would apply to the planned resource types in the ECDW resource group, and with what effect and enforcement mode. It is **not** enforcement or compliance evidence.
- Enforcement is shown only after deployment, from Policy Insights compliance state. A Deny effect counts as demonstrated only when a denied request appears in the activity log. No deliberate non-compliant deployment is planned in Sprint 1, so Deny effects stay "applicable, not demonstrated".
- Limitation L-4: the analyzer doesn't evaluate policy conditions against resource properties. It classifies by scope, exclusions, exemptions, enforcement mode and effect.

## Review checklist (John)

- [x] The class totals are consistent with 3 assignments in scope of `sub-sandbox`.
- [x] No ENFORCING rows. The 36 AUDIT rows touching planned types are recorded as "policy-applicable (audit only)" in the Sprint 1 control table.
- [x] Only aggregate counts are published; no identifiers.
