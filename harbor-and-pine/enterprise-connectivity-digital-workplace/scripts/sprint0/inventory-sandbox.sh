#!/usr/bin/env bash
# ECDW Sprint 0 — READ-ONLY inventory of the personal sandbox subscription.
#
# Every command below is a list/show/query. Nothing is created, changed or deleted.
# Raw output contains real identifiers and is written OUTSIDE the repository.
# Only the sanitized summary produced by sanitize-inventory.py may be committed.
#
# Usage (on Beehive, after `az login`):
#   ./inventory-sandbox.sh sub-sandbox ~/ecdw-private/inventory-$(date +%Y%m%d)
set -uo pipefail

EXPECTED_SUB_NAME="${1:?subscription display name, e.g. sub-sandbox}"
RAW_DIR="${2:?private output directory outside the repo}"

mkdir -p "$RAW_DIR" && chmod 700 "$RAW_DIR"
RAW_DIR="$(cd "$RAW_DIR" && pwd)"
if git -C "$RAW_DIR" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "Refusing: $RAW_DIR is inside a git work tree. Use a private folder outside any repo." >&2
  exit 2
fi

az account set --subscription "$EXPECTED_SUB_NAME" || exit 2
SUB_ID="$(az account show --query id -o tsv)"
SUB_NAME="$(az account show --query name -o tsv)"
[ "$SUB_NAME" = "$EXPECTED_SUB_NAME" ] || { echo "Subscription mismatch: $SUB_NAME" >&2; exit 2; }

log="$RAW_DIR/run.log"; : > "$log"
run() {  # run <name> <command...>  — never aborts the inventory on a single failure
  local name="$1"; shift
  if "$@" > "$RAW_DIR/$name.json" 2>> "$log"; then echo "ok   $name" | tee -a "$log"
  else echo "FAIL $name (see run.log)" | tee -a "$log"; fi
}
graph() {  # Resource Graph via REST, so no CLI extension is needed
  local name="$1" kql="$2"
  run "$name" az rest --method post \
    --url "https://management.azure.com/providers/Microsoft.ResourceGraph/resources?api-version=2022-10-01" \
    --body "$(python3 -c 'import json,sys; print(json.dumps({"subscriptions":[sys.argv[1]],"query":sys.argv[2],"options":{"resultFormat":"objectArray","$top":1000}}))' "$SUB_ID" "$kql")"
}

run account          az account show -o json
run cli-version      az version -o json

# 1. Subscription placement (management-group ancestry)
graph mg-ancestry "resourcecontainers | where type =~ 'microsoft.resources/subscriptions' | project name, mgChain = properties.managementGroupAncestorsChain"

# 2. Resource groups and resources
run resource-groups  az group list -o json
graph resources "resources | project name, type, resourceGroup, location, sku, tags, kind | order by resourceGroup asc, type asc"
run locks            az lock list -o json

# 3. Networks (address spaces, subnets, peerings) and Network Watcher
graph vnets "resources | where type =~ 'microsoft.network/virtualnetworks' | project name, resourceGroup, location, addressSpace = properties.addressSpace.addressPrefixes, subnets = properties.subnets, peerings = properties.virtualNetworkPeerings"
graph network-watchers "resources | where type =~ 'microsoft.network/networkwatchers' | project name, resourceGroup, location"
graph private-dns "resources | where type =~ 'microsoft.network/privatednszones' or type =~ 'microsoft.network/privatednszones/virtualnetworklinks' | project name, type, resourceGroup"

# 4. Policy: assignments at this scope, inherited from management groups, and child scopes
run policy-assignments az policy assignment list --disable-scope-strict-match -o json
run policy-exemptions  az policy exemption list --disable-scope-strict-match -o json

# 5. Defender for Cloud plans (pricing tier and sub-plan per plan)
run defender-pricing   az security pricing list -o json

# 6. Caller permissions at subscription scope (role names and scopes only)
ME="$(az ad signed-in-user show --query id -o tsv 2>>"$log" || true)"
[ -n "$ME" ] && run my-role-assignments az role assignment list --assignee "$ME" --all --include-inherited -o json

# 7. Cost guardrails already present (may be unsupported on some offer types)
run budgets            az consumption budget list -o json

echo
echo "Raw inventory written to $RAW_DIR (private). Next:"
echo "  python3 sanitize-inventory.py $RAW_DIR ../../evidence/sandbox-inventory"
