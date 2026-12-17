#!/usr/bin/env bash
# RB-01 — ECDW lab teardown with fail-closed safeguards (R09, R14).
#
# DEFAULT IS A DRY RUN: every safeguard is evaluated and reported; nothing is deleted.
# Deletion happens only with --execute AND --confirm-resource-group <exact name>, and
# only if every safeguard passed in this same run. Any failed, incomplete or unexpected
# check BLOCKS deletion. The Azure CLI default subscription is never changed.
#
# Usage (on Beehive):
#   ./teardown-ecdw.sh --subscription-id <GUID> --tenant-id <GUID> --expected-name sub-sandbox \
#       --resource-group rg-hp-ecdw-scus-01 --out "$HOME/ecdw-private/teardown-$(date +%Y%m%dT%H%M%S)"
#   # review the report, then (only with John's recorded approval):
#   ./teardown-ecdw.sh ...same arguments... --execute --confirm-resource-group rg-hp-ecdw-scus-01
#
# Dependency discovery (R09) queries ONLY the verified primary subscription plus any subscriptions
# listed in --authorized-subscription-ids; each must belong to the expected tenant. Employer, delegated
# (Lighthouse) or other unrelated subscriptions visible to the signed-in account are never queried.
# Limitation: a dependency living in a subscription that is not authorized here is invisible.
#
# Exit codes: 0 dry run READY, or deletion verified · 2 refused (arguments/identity/output folder)
#             4 BLOCKED by a safeguard (nothing deleted) · 1 deletion attempted but not verified
set -uo pipefail
umask 077

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SUPPORT=(python3 -I "$HERE/inventory_support.py")
GUID_RE='^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'
RG_RE='^rg-hp-ecdw-[a-z0-9-]{1,40}$'          # teardown may only ever target an ECDW group
PROJECT_TAG="harbor-and-pine-ecdw"

die() { echo "REFUSED: $*" >&2; exit 2; }

SUB_ID="" TENANT_ID="" EXPECTED_NAME="" RG="" OUT="" EXECUTE=0 CONFIRM="" EXTRA_SUBS=""
while [ $# -gt 0 ]; do
  case "$1" in
    --subscription-id) SUB_ID="${2:-}"; shift 2 ;;
    --tenant-id) TENANT_ID="${2:-}"; shift 2 ;;
    --expected-name) EXPECTED_NAME="${2:-}"; shift 2 ;;
    --resource-group) RG="${2:-}"; shift 2 ;;
    --out) OUT="${2:-}"; shift 2 ;;
    --execute) EXECUTE=1; shift ;;
    --confirm-resource-group) CONFIRM="${2:-}"; shift 2 ;;
    --authorized-subscription-ids) EXTRA_SUBS="${2:-}"; shift 2 ;;
    *) die "unknown argument: $1" ;;
  esac
done
[ -n "$SUB_ID" ] && [ -n "$TENANT_ID" ] && [ -n "$EXPECTED_NAME" ] && [ -n "$RG" ] && [ -n "$OUT" ] \
  || die "required: --subscription-id --tenant-id --expected-name --resource-group --out"
[[ "$SUB_ID" =~ $GUID_RE ]] || die "--subscription-id is not a GUID"
[[ "$TENANT_ID" =~ $GUID_RE ]] || die "--tenant-id is not a GUID"
AUTH_IDS="$SUB_ID"
IFS=',' read -r -a _extra <<<"$EXTRA_SUBS"
for s in "${_extra[@]}"; do
  s="${s//[[:space:]]/}"; [ -z "$s" ] && continue
  [[ "$s" =~ $GUID_RE ]] || die "--authorized-subscription-ids contains a non-GUID value"
  case ",$AUTH_IDS," in *",$s,"*) ;; *) AUTH_IDS="$AUTH_IDS,$s" ;; esac
done
[[ "$RG" =~ $RG_RE ]] || die "resource group '$RG' does not match the ECDW naming pattern; teardown refuses other groups"
if [ "$EXECUTE" -eq 1 ] && [ "$CONFIRM" != "$RG" ]; then
  die "--execute requires --confirm-resource-group $RG (exact match)"
fi

# Identity (no `az account set`)
acct="$(az account show --subscription "$SUB_ID" --output json 2>/dev/null)" || die "subscription not available to the signed-in account"
check="$(printf '%s' "$acct" | python3 -I -c '
import json, sys
a = json.load(sys.stdin); sub, tenant, name = sys.argv[1:4]; p = []
if a.get("id", "").lower() != sub.lower(): p.append("subscription id mismatch")
if a.get("tenantId", "").lower() != tenant.lower(): p.append("tenant id mismatch")
n = a.get("name")
if n != name: p.append(f"name is {n!r}, expected {name!r}")
print("; ".join(p))' "$SUB_ID" "$TENANT_ID" "$EXPECTED_NAME")" || die "could not parse az account output"
[ -z "$check" ] || die "identity verification failed: $check"

# Every authorized dependency-search subscription must be readable, enabled and in the expected tenant.
IFS=',' read -r -a _auth <<<"$AUTH_IDS"
for s in "${_auth[@]}"; do
  [ "$s" = "$SUB_ID" ] && continue
  sacct="$(az account show --subscription "$s" --output json 2>/dev/null)" || die "authorized subscription $s is not readable"
  verdict="$(printf '%s' "$sacct" | python3 -I -c '
import json, sys
try:
    a = json.load(sys.stdin)
    assert isinstance(a, dict)
except Exception:
    print("BLOCK: unparseable"); sys.exit(0)
sub, tenant = sys.argv[1].lower(), sys.argv[2].lower()
if str(a.get("id", "")).lower() != sub: print("BLOCK: id mismatch")
elif str(a.get("tenantId", "")).lower() != tenant: print("BLOCK: subscription is in a different tenant")
elif a.get("state") != "Enabled": print("BLOCK: not enabled")
else: print("OK")' "$s" "$TENANT_ID")"; vrc=$?
  [ "$vrc" -eq 0 ] && [ "$verdict" = "OK" ] || die "authorized subscription $s rejected: ${verdict:-parser failed}"
done

OUT="$("${SUPPORT[@]}" prepare-dir "$OUT")" || exit 2
mkdir -m 700 "$OUT/errors" || die "cannot create $OUT/errors"
RGID="$(printf '/subscriptions/%s/resourcegroups/%s' "$SUB_ID" "$RG" | tr '[:upper:]' '[:lower:]')"
EXPECTED=()
record() { "${SUPPORT[@]}" record --out-dir "$OUT" --name "$1" --status "$2" --exit-code "$3" --records "${4:-0}" --detail "$5" \
           || die "cannot write safeguard report"; printf '%-8s %-28s %s\n' "$2" "$1" "$5"; }

# check_rows <name> <description> <scope-flag> <kql>: PASS only if the query completes AND returns zero rows.
check_rows() {
  local name="$1" desc="$2" scope="$3" kql="$4" rc rows
  EXPECTED+=("$name")
  if [ "$scope" = authorized ]; then
    "${SUPPORT[@]}" graph --subscription-ids "$AUTH_IDS" --name "q-$name" --query "$kql" --out-dir "$OUT" 2>"$OUT/errors/$name.stderr"; rc=$?
  else
    "${SUPPORT[@]}" graph --subscription-id "$SUB_ID" --name "q-$name" --query "$kql" --out-dir "$OUT" 2>"$OUT/errors/$name.stderr"; rc=$?
  fi
  if [ "$rc" -ne 0 ]; then record "$name" blocked "$rc" 0 "query failed or incomplete: cannot prove '$desc'"; return; fi
  rows="$(python3 -I -c 'import json,sys; print(len(json.load(open(sys.argv[1]))["data"]))' "$OUT/q-$name.json" 2>/dev/null)" \
    || { record "$name" blocked 1 0 "result unreadable"; return; }
  if ! [[ "$rows" =~ ^[0-9]+$ ]]; then record "$name" blocked 1 0 "result count unparseable"; return; fi
  if [ "$rows" -eq 0 ]; then record "$name" ok 0 0 "$desc: none"
  else record "$name" blocked 4 "$rows" "$desc: $rows found (see q-$name.json)"; fi
}

echo "Safeguards for $RG (dry run: $([ "$EXECUTE" -eq 1 ] && echo no || echo yes))"

# S1 resource group exists and carries the ECDW ownership tags
EXPECTED+=(rg-ownership)
if rgjson="$(az group show --name "$RG" --subscription "$SUB_ID" --output json 2>"$OUT/errors/rg-ownership.stderr")"; then
  printf '%s\n' "$rgjson" > "$OUT/rg.json"
  # The parser must exit 0 AND print exactly "OK". Any crash, malformed or unexpected data,
  # empty output or other text blocks teardown (R14). Empty output is never treated as success.
  tagcheck="$(printf '%s' "$rgjson" | python3 -I -c '
import json, sys
try:
    g = json.load(sys.stdin)
except Exception:
    print("BLOCK: resource group JSON is malformed"); sys.exit(0)
if not isinstance(g, dict):
    print("BLOCK: resource group JSON is not an object"); sys.exit(0)
if str(g.get("name", "")).lower() != sys.argv[2].lower():
    print("BLOCK: returned resource group name does not match"); sys.exit(0)
t = g.get("tags")
if not isinstance(t, dict):
    print("BLOCK: tags missing or not an object"); sys.exit(0)
want = {"project": sys.argv[1], "managedBy": "bicep", "lifecycle": "temporary-lab"}
bad = [f"{k}={t.get(k)!r} (want {v!r})" for k, v in want.items() if t.get(k) != v]
print("BLOCK: ownership tags wrong: " + "; ".join(bad) if bad else "OK")' "$PROJECT_TAG" "$RG")"; trc=$?
  if [ "$trc" -eq 0 ] && [ "$tagcheck" = "OK" ]; then record rg-ownership ok 0 1 "tags project/managedBy/lifecycle match"
  else record rg-ownership blocked 4 1 "ownership check failed (parser exit $trc): ${tagcheck:-no output}"; fi
else
  record rg-ownership blocked 1 0 "resource group not found or unreadable"
fi

# S2 no delete/read-only locks at subscription scope or on/inside the group
EXPECTED+=(locks)
if az lock list --subscription "$SUB_ID" --output json > "$OUT/locks.json" 2>"$OUT/errors/locks.stderr"; then
  n="$(python3 -I -c '
import json, sys
sub, rgid = sys.argv[2].lower(), sys.argv[3]
hits = [l for l in json.load(open(sys.argv[1]))
        if (l.get("id") or "").lower().startswith(rgid + "/")
        or (l.get("id") or "").lower().startswith(f"/subscriptions/{sub}/providers/microsoft.authorization/locks/")]
print(len(hits))' "$OUT/locks.json" "$SUB_ID" "$RGID")" || n=err
  if ! [[ "$n" =~ ^[0-9]+$ ]]; then record locks blocked 1 0 "lock list unreadable"
  elif [ "$n" -eq 0 ]; then record locks ok 0 0 "no applicable locks"
  else record locks blocked 4 "$n" "$n lock(s) at subscription or group scope"; fi
else
  record locks blocked 1 0 "lock list failed"
fi

# S3 every resource in the group is ECDW-tagged (anything else may not be ours)
check_rows foreign-resources "resources in the group without project=$PROJECT_TAG" sub \
  "resources | where tolower(id) startswith '$RGID/' | where tostring(tags['project']) != '$PROJECT_TAG' | project id, type"

# S4–S9 external dependencies (R09): searched only in the authorized subscriptions ($AUTH_IDS)
check_rows inbound-peerings "VNets outside the group peered to ECDW VNets" authorized \
  "resources | where type =~ 'microsoft.network/virtualnetworks' and not(tolower(id) startswith '$RGID/') | mv-expand p = properties.virtualNetworkPeerings | where tolower(tostring(p.properties.remoteVirtualNetwork.id)) startswith '$RGID/' | project id, peering = tostring(p.name)"
check_rows external-dns-links "private DNS zones outside the group linked to ECDW VNets" authorized \
  "resources | where type =~ 'microsoft.network/privatednszones/virtualnetworklinks' and not(tolower(id) startswith '$RGID/') | where tolower(tostring(properties.virtualNetwork.id)) startswith '$RGID/' | project id"
check_rows ecdw-zone-links-out "ECDW private DNS zones linked to VNets outside the group" authorized \
  "resources | where type =~ 'microsoft.network/privatednszones/virtualnetworklinks' and tolower(id) startswith '$RGID/' | where not(tolower(tostring(properties.virtualNetwork.id)) startswith '$RGID/') | project id"
check_rows external-private-endpoints "private endpoints outside the group targeting ECDW resources" authorized \
  "resources | where type =~ 'microsoft.network/privateendpoints' and not(tolower(id) startswith '$RGID/') | mv-expand c = array_concat(properties.privateLinkServiceConnections, properties.manualPrivateLinkServiceConnections) | where tolower(tostring(c.properties.privateLinkServiceId)) startswith '$RGID/' | project id"
check_rows external-nics "network interfaces outside the group attached to ECDW subnets" authorized \
  "resources | where type =~ 'microsoft.network/networkinterfaces' and not(tolower(id) startswith '$RGID/') | mv-expand ipc = properties.ipConfigurations | where tolower(tostring(ipc.properties.subnet.id)) startswith '$RGID/' | project id"
check_rows flow-logs "flow logs (in Network Watcher groups) targeting ECDW resources" authorized \
  "resources | where type =~ 'microsoft.network/networkwatchers/flowlogs' | where tolower(tostring(properties.targetResourceId)) startswith '$RGID/' | project id"

"${SUPPORT[@]}" report --out-dir "$OUT" --expected "${EXPECTED[@]}" >/dev/null; verdict=$?
if [ "$verdict" -ne 0 ]; then
  echo; echo "BLOCKED: at least one safeguard did not pass. Nothing was deleted. Evidence: $OUT"
  exit 4
fi
if [ "$EXECUTE" -ne 1 ]; then
  echo; echo "READY (dry run): all safeguards passed. Nothing was deleted. Re-run with --execute --confirm-resource-group $RG after approval."
  exit 0
fi

echo; echo "Deleting $RG (all safeguards passed in this run)…"
az group delete --name "$RG" --subscription "$SUB_ID" --yes > "$OUT/delete.out" 2> "$OUT/errors/delete.stderr"; drc=$?
exists="$(az group exists --name "$RG" --subscription "$SUB_ID" 2>>"$OUT/errors/delete.stderr")"
if [ "$drc" -eq 0 ] && [ "$exists" = "false" ]; then
  echo "VERIFIED: $RG no longer exists. Record cost actuals on Dec 28–29 (billing latency)."
  exit 0
fi
echo "NOT VERIFIED: delete exit $drc, exists=$exists. Do not delete individual resources; investigate errors/delete.stderr."
exit 1
