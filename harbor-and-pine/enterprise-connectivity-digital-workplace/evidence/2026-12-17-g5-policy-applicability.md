# G5 evidence: policy applicability for `rg-hp-ecdw-scus-01` (static analysis)

| | |
|---|---|
| Gate | G5 (policy applicability). **Exit 0 recorded on Beehive; the summary lines below must be pasted and reviewed before G5 is marked passed.** |
| Executed by | John, on Beehive, 2026-12-17 (after the COMPLETE inventory `inventory-20261217T205357`) |
| Tool | `scripts/sprint0/policy_applicability.py <private inventory> --resource-group rg-hp-ecdw-scus-01` |
| Exit code | **0**: every assignment resolved; no NEEDS_REVIEW rows |
| Inputs | 3 policy assignments, 213 policy definitions, 0 exemptions (inventory collections, all `ok`) |
| What is published | The class counts and the Result line only. The full report stays private: it lists assignment names and scopes, which are masked but still describe the subscription's policy estate. |

## Summary (paste from the private report)

```text
<paste the "Summary:" line here>
<paste the "**Result: …**" line here>
```

Produce both lines on Beehive with:
`grep -E '^Summary:|^\*\*Result' ~/ecdw-private/policy-applicability-<stamp>.md`

## How to read this (R12 evidence model)

- This is **applicability**: which assignments would apply to the planned resource types in the ECDW resource group, and with what effect and enforcement mode. It is **not** enforcement or compliance evidence.
- Enforcement is shown only after deployment, from Policy Insights compliance state. A Deny effect counts as demonstrated only when a denied request appears in the activity log. No deliberate non-compliant deployment is planned in Sprint 1, so Deny effects stay "applicable, not demonstrated".
- Limitation L-4: the analyzer doesn't evaluate policy conditions against resource properties. It classifies by scope, exclusions, exemptions, enforcement mode and effect.

## Review checklist (John)

- [ ] The Summary counts are consistent with 3 assignments in scope of `sub-sandbox`.
- [ ] Any ENFORCING or AUDIT rows touching the planned types (VNet, NSG, storage, private endpoint, private DNS, VM, NIC, disk) are noted in the control table as "policy-applicable".
- [ ] No identifiers in the pasted lines.
