#!/usr/bin/env bash
# Re-verify every pinned CI dependency against its authoritative upstream source.
# Read-only: queries public GitHub and PyPI metadata; changes nothing in the repo or in Azure.
#
#   1. GitHub Actions: each `uses: owner/repo@<sha> # vX.Y.Z` must equal the upstream tag's commit.
#   2. Bicep: the published release-asset digest for bicep-linux-x64 must equal BICEP_SHA256 AND the
#      downloaded file must hash to it. The downloaded binary is executed (to compare its reported
#      commit with the tag) ONLY after both checks pass; any failure stops the script first (R02).
#   3. Python: each --hash in requirements-ci.txt must equal PyPI's published sha256.
#
# Fail-closed: a section that parses zero pins is a failure, never a pass (R02).
# Exit codes: 0 all verified · 1 verification failed · 2 setup error (missing tool/file)
#
# Usage (repo root):  bash harbor-and-pine/enterprise-connectivity-digital-workplace/scripts/sprint0/verify-upstream-pins.sh
# Needs: git, curl, python3, sha256sum and `gh` (signed in; any version) for the Bicep asset digest via `gh api`.
# Test hooks (never needed in normal use): PYPI_JSON_BASE overrides https://pypi.org/pypi.
set -uo pipefail

ROOT="$(git rev-parse --show-toplevel)" || { echo "SETUP  not inside a git repository" >&2; exit 2; }
WF="$ROOT/.github/workflows/ecdw-static.yml"
REQ="$ROOT/harbor-and-pine/enterprise-connectivity-digital-workplace/requirements-ci.txt"
for f in "$WF" "$REQ"; do [ -f "$f" ] || { echo "SETUP  missing $f" >&2; exit 2; }; done
for t in curl python3 sha256sum; do command -v "$t" >/dev/null || { echo "SETUP  $t not found" >&2; exit 2; }; done

fail=0
ok()    { printf 'OK    %s\n' "$*"; }
bad()   { printf 'FAIL  %s\n' "$*"; fail=1; }
abort() { printf 'FAIL  %s\nSTOP  verification aborted before any downloaded code was executed.\n' "$*"; exit 1; }

# ---------------------------------------------------------------- 1. GitHub Actions
echo "== GitHub Actions"
n_actions=0
while IFS= read -r line; do
  repo="$(sed -E 's/.*uses:[[:space:]]*([^@[:space:]]+)@([0-9a-f]{40}).*/\1/' <<<"$line")"
  sha="$(sed -E 's/.*uses:[[:space:]]*([^@[:space:]]+)@([0-9a-f]{40}).*/\2/' <<<"$line")"
  tag="$(sed -nE 's/.*#[[:space:]]*(v[0-9][^[:space:]]*).*/\1/p' <<<"$line")"
  n_actions=$((n_actions + 1))
  if [ -z "$tag" ]; then bad "$repo@$sha has no '# vX.Y.Z' tag comment to verify against"; continue; fi
  up="$(git ls-remote "https://github.com/$repo" "refs/tags/$tag" "refs/tags/$tag^{}" 2>/dev/null | awk '{print $1}' | tail -1)"
  if [ -n "$up" ] && [ "$up" = "$sha" ]; then ok "$repo $tag = $sha"
  else bad "$repo $tag: pinned $sha, upstream ${up:-<unavailable>}"; fi
done < <(grep -E 'uses:[[:space:]]*[^@[:space:]]+@[0-9a-f]{40}' "$WF")
unpinned="$(grep -E 'uses:[[:space:]]*[^@[:space:]]+@' "$WF" | grep -vcE '@[0-9a-f]{40}')"
[ "$unpinned" -eq 0 ] || bad "$unpinned action reference(s) not pinned to a full commit SHA"
[ "$n_actions" -gt 0 ] || bad "zero SHA-pinned actions parsed from $WF (cannot report success)"

# ---------------------------------------------------------------- 2. Bicep (fail-closed ordering)
echo "== Bicep"
ver="$(sed -nE 's/^[[:space:]]*BICEP_VERSION:[[:space:]]*(v[0-9.]+).*/\1/p' "$WF")"
pin="$(sed -nE 's/^[[:space:]]*BICEP_SHA256:[[:space:]]*([0-9a-f]{64}).*/\1/p' "$WF")"
[ -n "$ver" ] && [ -n "$pin" ] || abort "BICEP_VERSION or BICEP_SHA256 not found in $WF"
command -v gh >/dev/null || abort "gh CLI not found: the published asset digest cannot be read"
# Read the digest from the REST API directly. `gh release view --json assets` returns digest=null on
# older gh builds (observed with gh 2.46.0) even when GitHub publishes one. Errors stay visible.
gh_err="$(mktemp)"
digest="$(gh api "repos/Azure/bicep/releases/tags/$ver" \
          --jq '.assets[] | select(.name=="bicep-linux-x64") | .digest' 2>"$gh_err")"; gh_rc=$?
if [ "$gh_rc" -ne 0 ]; then
  msg="$(head -c 300 "$gh_err" | tr '\n' ' ')"; rm -f "$gh_err"
  abort "published digest for bicep-linux-x64 $ver is unavailable (gh api exit $gh_rc: ${msg:-no error text})"
fi
rm -f "$gh_err"
case "$digest" in ""|null) abort "published digest for bicep-linux-x64 $ver is unavailable (API returned ${digest:-nothing})" ;; esac
[ "$digest" = "sha256:$pin" ] || abort "pinned sha256:$pin differs from published $digest"
ok "bicep-linux-x64 $ver: pin = published release digest"

tmp="$(mktemp)"; trap 'rm -f "$tmp"' EXIT
curl -fsSL -o "$tmp" "https://github.com/Azure/bicep/releases/download/$ver/bicep-linux-x64" \
  || abort "download of bicep-linux-x64 $ver failed"
got="$(sha256sum "$tmp" | cut -d' ' -f1)"
[ "$got" = "$pin" ] || abort "downloaded file sha256 $got != pin $pin"
ok "downloaded binary sha256 = pin"

# Only reached when digest AND checksum both matched.
if [ "$(uname -s)-$(uname -m)" = "Linux-x86_64" ]; then
  chmod +x "$tmp"
  commit="$("$tmp" --version 2>/dev/null | sed -nE 's/.*\(([0-9a-f]+)\).*/\1/p')"
  tagc="$(git ls-remote https://github.com/Azure/bicep "refs/tags/$ver" 2>/dev/null | cut -c1-"${#commit}")"
  if [ -n "$commit" ] && [ "$commit" = "$tagc" ]; then ok "binary reports commit $commit = tag $ver"
  else bad "binary commit ${commit:-?} vs tag ${tagc:-?}"; fi
else
  echo "SKIP  binary self-report (not Linux-x86_64)"
fi

# ---------------------------------------------------------------- 3. Python (PyPI)
echo "== Python (PyPI)"
python3 -I - "$REQ" "${PYPI_JSON_BASE:-https://pypi.org/pypi}" <<'PY' || fail=1
import json, re, sys, urllib.request
text = open(sys.argv[1]).read().replace("\\\n", " ")
base = sys.argv[2].rstrip("/")
pins = re.findall(r"^([A-Za-z0-9_.-]+)==(\S+)\s+--hash=sha256:([0-9a-f]{64})", text, re.M)
reqs = [l for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")]
bad = 0
if not pins:
    print("FAIL  zero hash-pinned requirements parsed (cannot report success)"); sys.exit(1)
if len(pins) != len(reqs):
    print(f"FAIL  {len(reqs)} requirement lines but {len(pins)} hash pins (unpinned entries present)"); bad = 1
for name, ver, sha in pins:
    try:
        data = json.load(urllib.request.urlopen(f"{base}/{name}/{ver}/json", timeout=30))
        published = {u["digests"]["sha256"]: u["filename"] for u in data["urls"]}
    except Exception as exc:  # network, JSON or schema problem -> fail closed
        print(f"FAIL  {name}=={ver}: PyPI metadata unavailable ({exc.__class__.__name__})"); bad = 1; continue
    if sha in published:
        print(f"OK    {name}=={ver} ({published[sha]})")
    else:
        print(f"FAIL  {name}=={ver}: pinned hash not among PyPI files"); bad = 1
sys.exit(bad)
PY

echo
if [ "$fail" -eq 0 ]; then echo "All pins verified against upstream."; exit 0; fi
echo "One or more pins FAILED verification."; exit 1
