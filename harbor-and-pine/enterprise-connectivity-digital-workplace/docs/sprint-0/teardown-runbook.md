# RB-01 — ECDW lab teardown

| Field | Value |
|---|---|
| Version | 0.1 (proposed) |
| Date | 2026-12-17 |
| Status | Proposed. To be used after Sprint 1 evidence capture. |
| Scope | `rg-hp-ecdw-scus-01` in `sub-sandbox` **only** |
| Approver | John |

## Preconditions

- [ ] Evidence for every executed test is saved and sanitized (test register updated).
- [ ] John has approved teardown in the evidence log (date and time).
- [ ] The pre-deployment sandbox inventory exists, so "before" and "after" can be compared.

## Steps

```bash
RG=rg-hp-ecdw-scus-01
az account set --subscription sub-sandbox
test "$(az account show --query name -o tsv)" = "sub-sandbox"

# 1. Show exactly what will be deleted. Stop if anything unexpected is listed.
az resource list -g "$RG" --query "[].{name:name,type:type}" -o table
az group show -n "$RG" --query "tags" -o json        # must show managedBy=bicep, project=harbor-and-pine-ecdw

# 2. Check nothing outside the group depends on ECDW (peerings from other VNets).
az network vnet list --query "[?resourceGroup!='$RG'].{vnet:name, peers:virtualNetworkPeerings[].remoteVirtualNetwork.id}" -o json \
  | grep -i "$RG" && echo "STOP: a VNet outside ECDW peers into it" || echo "No external peerings into ECDW"

# 3. Delete the resource group (the only destructive command in this runbook).
az group delete -n "$RG" --yes            # waits for completion; omit --no-wait on purpose

# 4. Verify.
az group exists -n "$RG"                                    # expect: false
az resource list --tag project=harbor-and-pine-ecdw -o table   # expect: empty
az network private-dns zone list --query "[?resourceGroup=='$RG']" -o table  # expect: empty
```

## Afterwards

| Check | Expected | Record |
|---|---|---|
| Resource group gone | `false` | Command output (sanitized) |
| No ECDW-tagged resources anywhere in the subscription | Empty | Command output |
| Network Watcher | Unchanged from the pre-deployment inventory | Note only |
| Budget | RG-scoped budget removed with the group; confirm in Cost Management | Note |
| Cost actuals | Cost Management, filtered on `project=harbor-and-pine-ecdw`. Charges can take 24–72 h to appear, so re-check on Dec 28–29. | Actual vs estimate |

## Rollback / failure handling

- If the delete fails (dependency, lock, or a resource still provisioning), **don't** delete individual resources outside the group. Re-run step 1, record the error, and retry once.
- If a soft-deleted resource blocks a future redeploy with the same name (a storage account name can be recovered for a limited time), use a new globally unique name rather than purging.
