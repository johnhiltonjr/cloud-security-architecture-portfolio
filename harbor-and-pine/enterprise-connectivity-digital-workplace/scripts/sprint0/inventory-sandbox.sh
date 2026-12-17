#!/usr/bin/env bash
# ECDW Sprint 0 — READ-ONLY inventory of the authorized personal sandbox subscription.
#
# Every Azure call is a list/show/query. Nothing is created, changed or deleted.
# The Azure CLI default subscription is NOT changed: every call names the
# subscription explicitly (--subscription / --scope / Resource Graph body).
# Raw output holds real identifiers and is written to a private (0700) folder
# outside any git work tree. Only sanitize-inventory.py output may be committed.
#
# Usage (on Beehive, after `az login`):
#   ./inventory-sandbox.sh \
#       --subscription-id <authorized personal subscription GUID> \
#       --tenant-id       <expected tenant GUID> \
#       --expected-name   sub-sandbox \
#       --out             "$HOME/ecdw-private/inventory-$(date +%Y%m%dT%H%M%S)"
#
# Exit codes: 0 complete · 2 refused (usage, identity or output-folder check) ·
#             3 inventory incomplete (see collection report) · 1 unexpected error
set -uo pipefail
umask 077

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SUPPORT=(python3 -I "$HERE/inventory_support.py")
GUID_RE='^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'

die() { echo "REFUSED: $*" >&2; exit 2; }
usage() { sed -n '2,20p' "$0" >&2; exit 2; }

SUB_ID="" TENANT_ID="" EXPECTED_NAME="" OUT=""
while [ $# -gt 0 ]; do
  case "$1" in
    --subscription-id) SUB_ID="${2:-}"; shift 2 ;;
    --tenant-id)       TENANT_ID="${2:-}"; shift 2 ;;
    --expected-name)   EXPECTED_NAME="${2:-}"; shift 2 ;;
    --out)             OUT="${2:-}"; shift 2 ;;
    -h|--help)         usage ;;
    *)                 die "unknown argument: $1" ;;
  esac
done
[ -n "$SUB_ID" ] && [ -n "$TENANT_ID" ] && [ -n "$EXPECTED_NAME" ] && [ -n "$OUT" ] || usage
[[ "$SUB_ID" =~ $GUID_RE ]]    || die "--subscription-id is not a GUID"
[[ "$TENANT_ID" =~ $GUID_RE ]] || die "--tenant-id is not a GUID"
command -v az >/dev/null      || die "Azure CLI (az) not found"
command -v python3 >/dev/null || die "python3 not found"

# 1. Identity checks before anything is written. No `az account set`.
acct="$(az account show --subscription "$SUB_ID" --output json 2>/dev/null)" \
  || die "subscription $SUB_ID is not available to the signed-in account (run az login)"
check="$(printf '%s' "$acct" | python3 -I -c '
import json, sys
a = json.load(sys.stdin)
sub, tenant, name = sys.argv[1:4]
problems = []
if a.get("id", "").lower() != sub.lower():          problems.append("subscription id mismatch")
if a.get("tenantId", "").lower() != tenant.lower(): problems.append("tenant id mismatch")
actual_name, state = a.get("name"), a.get("state")
if actual_name != name:                             problems.append(f"name is {actual_name!r}, expected {name!r}")
if state != "Enabled":                              problems.append(f"state is {state!r}")
print("; ".join(problems))' "$SUB_ID" "$TENANT_ID" "$EXPECTED_NAME")" || die "could not parse az account output"
[ -z "$check" ] || die "identity verification failed: $check"
echo "Verified: subscription '$EXPECTED_NAME' in the expected tenant (IDs not printed)."

# 2. Private output folder (absolute, outside git, not a symlink, new/empty, 0700, owner-only).
OUT="$("${SUPPORT[@]}" prepare-dir "$OUT")" || exit 2
mkdir -m 700 "$OUT/errors" || die "cannot create $OUT/errors"
printf '%s\n' "$acct" > "$OUT/account.json" || die "cannot write to $OUT"
"${SUPPORT[@]}" record --out-dir "$OUT" --name account --status ok --exit-code 0 --records 1 --detail "identity verified" \
  || die "cannot write collection report"
echo "Private output: $OUT"

EXPECTED=(account)

# run_az <name> <az args...>: capture JSON, stderr and status; never abort the inventory.
run_az() {
  local name="$1"; shift
  EXPECTED+=("$name")
  local out="$OUT/$name.json" err="$OUT/errors/$name.stderr" rc records status detail
  az "$@" --output json > "$out" 2> "$err"; rc=$?
  if [ "$rc" -eq 0 ]; then
    records="$(python3 -I -c '
import json, sys
d = json.load(open(sys.argv[1]))
d = d.get("value", d) if isinstance(d, dict) else d
print(len(d) if isinstance(d, list) else 1)' "$out" 2>/dev/null)"
    if [ -n "$records" ]; then status=ok; detail="az exit 0"
    else status=failed; records=0; detail="output was not valid JSON"; rc=1; fi
  else
    status=failed; records=0; detail="az exit $rc: $(head -c 300 "$err" | tr '\n' ' ')"
  fi
  "${SUPPORT[@]}" record --out-dir "$OUT" --name "$name" --status "$status" --exit-code "$rc" \
    --records "$records" --detail "$detail" || die "cannot write collection report"
  printf '%-6s %s\n' "$status" "$name"
}

# run_graph <name> <kql>: paginated Resource Graph query scoped to this subscription only.
run_graph() {
  local name="$1" kql="$2" rc
  EXPECTED+=("$name")
  "${SUPPORT[@]}" graph --subscription-id "$SUB_ID" --name "$name" --query "$kql" --out-dir "$OUT" \
    2> "$OUT/errors/$name.stderr"; rc=$?
  case "$rc" in 0) echo "ok     $name" ;; 3) echo "INCOMPLETE $name" ;; *) echo "failed $name" ;; esac
}

SUB_SCOPE="/subscriptions/$SUB_ID"

run_az cli-version version

# Subscription placement (management-group ancestry). Projections keep `id` so results can be paged.
run_graph mg-ancestry "resourcecontainers | where type =~ 'microsoft.resources/subscriptions' | project id, name, mgChain = properties.managementGroupAncestorsChain"

# Resource groups and resources
run_az resource-groups group list --subscription "$SUB_ID"
run_graph resources "resources | project id, name, type, resourceGroup, location, sku, tags, kind | order by id asc"
run_az locks lock list --subscription "$SUB_ID"

# Networks, Network Watcher, private DNS
run_graph vnets "resources | where type =~ 'microsoft.network/virtualnetworks' | project id, name, resourceGroup, location, addressSpace = properties.addressSpace.addressPrefixes, subnets = properties.subnets, peerings = properties.virtualNetworkPeerings | order by id asc"
run_graph network-watchers "resources | where type =~ 'microsoft.network/networkwatchers' | project id, name, resourceGroup, location | order by id asc"
run_graph private-dns "resources | where type =~ 'microsoft.network/privatednszones' or type =~ 'microsoft.network/privatednszones/virtualnetworklinks' | project id, name, type, resourceGroup | order by id asc"

# Policy: assignments and exemptions at, inherited into, and below this subscription
run_az policy-assignments policy assignment list --scope "$SUB_SCOPE" --disable-scope-strict-match
run_az policy-exemptions  policy exemption list  --scope "$SUB_SCOPE" --disable-scope-strict-match
# Definitions (and initiative members) referenced by those assignments: read-only GETs (R11)
EXPECTED+=(policy-definitions)
"${SUPPORT[@]}" policy-defs --out-dir "$OUT" 2> "$OUT/errors/policy-definitions.stderr"
case "$?" in 0) echo "ok     policy-definitions" ;; *) echo "INCOMPLETE policy-definitions" ;; esac

# Defender for Cloud plans
run_az defender-pricing security pricing list --subscription "$SUB_ID"

# Caller's role assignments relevant to this subscription
ME="$(az ad signed-in-user show --query id --output tsv 2>"$OUT/errors/signed-in-user.stderr")"
if [ -n "$ME" ]; then
  run_az my-role-assignments role assignment list --assignee "$ME" --scope "$SUB_SCOPE" --include-inherited
else
  EXPECTED+=(my-role-assignments)
  "${SUPPORT[@]}" record --out-dir "$OUT" --name my-role-assignments --status failed --exit-code 1 \
    --detail "signed-in user object ID unavailable (service principal or Graph error)" || die "cannot write collection report"
  echo "failed my-role-assignments"
fi

# Existing cost guardrails (unsupported on some offer types; recorded as failed, not hidden)
run_az budgets consumption budget list --subscription "$SUB_ID"

"${SUPPORT[@]}" report --out-dir "$OUT" --expected "${EXPECTED[@]}"; rc=$?
echo
echo "Raw inventory: $OUT (private; do not commit). Next:"
echo "  python3 $HERE/sanitize-inventory.py \"$OUT\" \"\$HOME/ecdw-private/sanitized-<stamp>\"            # private, real ranges"
echo "  python3 $HERE/sanitize-inventory.py \"$OUT\" <ecdw>/evidence/sandbox-inventory --public   # repo, ranges withheld"
exit "$rc"
