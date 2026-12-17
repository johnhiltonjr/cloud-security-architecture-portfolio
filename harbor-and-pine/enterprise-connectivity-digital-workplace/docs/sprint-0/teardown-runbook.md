# RB-01 — ECDW lab teardown

| Field | Value |
|---|---|
| Version | 0.3 (proposed; revised for R09, R14; acceptance corrections Dec 17) |
| Date | 2026-12-17 |
| Status | Proposed. To be used after Sprint 1 evidence capture. |
| Tool | `scripts/sprint0/teardown-ecdw.sh` (replaces the manual commands in v0.1, whose external-peering check could not stop the deletion) |
| Scope | Only resource groups matching `rg-hp-ecdw-*` in the verified subscription |
| Approver | John |

## Preconditions

- [ ] Evidence for every executed test is saved and sanitized.
- [ ] The pre-deployment inventory exists (for before/after comparison).
- [ ] John's teardown approval is recorded in the evidence log (date and time).

## Step 1: dry run (default; deletes nothing)

```bash
bash scripts/sprint0/teardown-ecdw.sh --subscription-id <GUID> --tenant-id <GUID> --expected-name sub-sandbox \
  --resource-group rg-hp-ecdw-scus-01 --out "$HOME/ecdw-private/teardown-$(date +%Y%m%dT%H%M%S)" \
  [--authorized-subscription-ids <GUID>[,<GUID>…]]   # optional: other PERSONAL subscriptions only
```

Every safeguard must report `ok`. **Any** failure, incomplete query or unexpected finding → `BLOCKED` (exit 4) and nothing is deleted.

| Safeguard | Blocks when | Search scope |
|---|---|---|
| S1 rg-ownership | RG missing, or tags `project` / `managedBy` / `lifecycle` aren't the ECDW values | RG |
| S2 locks | Any lock at subscription scope, on the RG, or on a resource in it | Subscription |
| S3 foreign-resources | Any resource in the RG without `project=harbor-and-pine-ecdw` | RG |
| S4 inbound-peerings | A VNet **outside** the RG peers to an ECDW VNet (R09) | **Authorized subscriptions only** |
| S5 external-dns-links | A private DNS zone outside the RG links to an ECDW VNet | Authorized subscriptions only |
| S6 ecdw-zone-links-out | The ECDW private zone links to a VNet outside the RG (others resolve through it) | Authorized subscriptions only |
| S7 external-private-endpoints | A private endpoint outside the RG targets an ECDW resource | Authorized subscriptions only |
| S8 external-nics | A NIC outside the RG sits in an ECDW subnet | Authorized subscriptions only |
| S9 flow-logs | A flow log (in a Network Watcher group) targets an ECDW resource | Authorized subscriptions only |

Fail-closed design: a check passes only if its query **completed** and returned **zero rows**. The query helper also records its own status in the same report, so a failed query blocks even if a check's own logic were wrong (verified by mutation testing).

**Search scope (R09, corrected Dec 17):** dependency queries run **only** against the verified primary subscription (`sub-sandbox`) plus any subscription IDs passed explicitly in `--authorized-subscription-ids`. Each extra ID must be readable, `Enabled` and in the **same tenant** as the primary, or the script refuses (exit 2) before writing anything. Employer, delegated (Lighthouse) and other unrelated subscriptions visible to the signed-in account are **never queried**; the helper has no tenant-wide mode.

**Visibility limitations:**
1. A dependency that lives in a subscription *not* listed (for example, a personal subscription John forgot to authorize) is invisible, and teardown could proceed while it exists. Mitigation: list every personal subscription that hosts H&P lab networks; record the authorized list in the teardown evidence.
2. Cross-tenant dependencies (for example, a peering from another tenant's VNet) can't be discovered by design. ECDW creates none, and the R09 checks don't claim to detect them.
3. Resource Graph can lag very recent changes; the script re-checks in the same run as the delete, but a change made seconds earlier might not appear.

## Step 2: execute (only after approval)

```bash
bash scripts/sprint0/teardown-ecdw.sh …same arguments… --execute --confirm-resource-group rg-hp-ecdw-scus-01
```

The script re-runs every safeguard in the same invocation (no gap between check and delete). It deletes only if all pass, then verifies `az group exists` = `false`. Exit 0 means verified; exit 1 means attempted but not verified. In that case, **don't delete individual resources**: investigate `errors/delete.stderr`.

## Step 3: post-teardown checks (manual, read-only)

| Check | Expected | Record |
|---|---|---|
| No ECDW-tagged resources in the subscription | `az resource list --tag project=harbor-and-pine-ecdw --subscription <id>` is empty (allow a few minutes) | Output |
| No orphaned role assignments at deleted ECDW scopes | `az role assignment list --all --subscription <id> --query "[?contains(scope,'rg-hp-ecdw')]"` is empty. If any remain, they are reported for approval; never deleted automatically. | Output |
| Network Watcher | Unchanged from the pre-deployment inventory | Note |
| Cost actuals | Cost Management for the sprint dates, by RG and for the whole subscription (Defender), re-checked Dec 28–29 because of billing latency | Actual vs `cost-model.json` planned scenario |
