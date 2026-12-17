# G7 evidence: pre-deployment teardown dry run (Beehive, exit 4 as expected)

| | |
|---|---|
| Gate | G7 (pre-deployment teardown dry run; closes limitation L-5). **Passed.** |
| Executed by | John, on Beehive, 2026-12-17 21:48 UTC |
| Commit | `2e4035dc36e06ff1572bced0d492c16238f86bf9` |
| Target | `rg-hp-ecdw-scus-01` in `sub-sandbox`, not yet created (`az group exists` returned `false`) |
| Scope | Primary subscription only; no `--authorized-subscription-ids` |
| Expected | Exit 4. The run blocks **only** on `rg-ownership`, and every dependency query completes against the real service. |
| Exit code | **4**, as expected. Nothing was deleted. |
| Disclosure review | Subscription and tenant identifiers were passed through shell variables and never printed. The evidence folder is private. |

## Output (verbatim)

```text
Safeguards for rg-hp-ecdw-scus-01 (dry run: yes)
blocked  rg-ownership                 resource group not found or unreadable
ok       locks                        no applicable locks
ok       foreign-resources            resources in the group without project=harbor-and-pine-ecdw: none
ok       inbound-peerings             VNets outside the group peered to ECDW VNets: none
ok       external-dns-links           private DNS zones outside the group linked to ECDW VNets: none
ok       ecdw-zone-links-out          ECDW private DNS zones linked to VNets outside the group: none
ok       external-private-endpoints   private endpoints outside the group targeting ECDW resources: none
ok       external-nics                network interfaces outside the group attached to ECDW subnets: none
ok       flow-logs                    flow logs (in Network Watcher groups) targeting ECDW resources: none

BLOCKED: at least one safeguard did not pass. Nothing was deleted. Evidence: <private folder>
Teardown dry-run exit code: 4
```

## What this proves, and what it doesn't

- **Proves:** the ownership safeguard fails closed on a missing group. All eight dependency and lock queries ran against Azure Resource Graph and ARM without errors, which closes L-5 (the queries had previously been exercised only against stubs).
- **Doesn't prove:** that the dependency queries *detect* a real dependency. With no ECDW resources, "none" is the only possible answer. Detection is shown in RB-01's dry run after deployment. Before teardown, deliberately confirm that at least one check flags something it should.
