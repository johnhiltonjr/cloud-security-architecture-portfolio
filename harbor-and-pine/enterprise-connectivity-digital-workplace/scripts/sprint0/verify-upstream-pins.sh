#!/usr/bin/env bash
# Re-verify every pinned CI dependency against its authoritative upstream source.
# Read-only: queries public GitHub and PyPI metadata; changes nothing.
#
#   1. GitHub Actions: each `uses: owner/repo@<sha> # vX.Y.Z` must equal the upstream tag's commit.
#   2. Bicep: BICEP_SHA256 must equal the release asset digest GitHub publishes for
#      bicep-linux-x64, AND the tag must point at the commit the binary reports.
#   3. Python: each --hash in requirements-ci.txt must equal PyPI's published sha256.
#
# Usage (repo root):  bash harbor-and-pine/enterprise-connectivity-digital-workplace/scripts/sprint0/verify-upstream-pins.sh
# Needs: git, curl, python3; `gh` (signed in) for the Bicep asset digest.
set -uo pipefail
ROOT="$(git rev-parse --show-toplevel)" || exit 2
WF="$ROOT/.github/workflows/ecdw-static.yml"
REQ="$ROOT/harbor-and-pine/enterprise-connectivity-digital-workplace/requirements-ci.txt"
fail=0
ok()  { printf 'OK    %s\n' "$*"; }
bad() { printf 'FAIL  %s\n' "$*"; fail=1; }

echo "== GitHub Actions"
grep -E '^\s*-?\s*uses:\s*[^ ]+@[0-9a-f]{40}' "$WF" | while read -r line; do
  ref="$(sed -E 's/.*uses:\s*([^ ]+)@([0-9a-f]{40}).*/\1 \2/' <<<"$line")"
  tag="$(sed -nE 's/.*#\s*(v[0-9][^ ]*).*/\1/p' <<<"$line")"
  set -- $ref
  up="$(git ls-remote "https://github.com/$1" "refs/tags/$tag" "refs/tags/$tag^{}" | awk '{print $1}' | tail -1)"
  [ "$up" = "$2" ] && ok "$1 $tag = $2" || { echo "FAIL  $1 $tag: pinned $2, upstream ${up:-<missing>}"; touch /tmp/.pins-fail; }
done
[ -f /tmp/.pins-fail ] && { fail=1; rm -f /tmp/.pins-fail; }

echo "== Bicep"
ver="$(sed -nE 's/^\s*BICEP_VERSION:\s*(v[0-9.]+).*/\1/p' "$WF")"
pin="$(sed -nE 's/^\s*BICEP_SHA256:\s*([0-9a-f]{64}).*/\1/p' "$WF")"
if command -v gh >/dev/null; then
  digest="$(gh release view "$ver" -R Azure/bicep --json assets \
            --jq '.assets[] | select(.name=="bicep-linux-x64") | .digest' 2>/dev/null)"
  [ "$digest" = "sha256:$pin" ] && ok "bicep-linux-x64 $ver digest = published release digest" \
                                || bad "bicep-linux-x64 $ver: pinned sha256:$pin, published ${digest:-<unavailable>}"
else
  bad "gh CLI not found: cannot read the published asset digest"
fi
tmp="$(mktemp)"; trap 'rm -f "$tmp"' EXIT
curl -fsSL -o "$tmp" "https://github.com/Azure/bicep/releases/download/$ver/bicep-linux-x64" || bad "download failed"
got="$(sha256sum "$tmp" | cut -d' ' -f1)"
[ "$got" = "$pin" ] && ok "downloaded binary sha256 = pin" || bad "downloaded sha256 $got != pin"
if [ "$(uname -s)-$(uname -m)" = "Linux-x86_64" ]; then
  chmod +x "$tmp"
  commit="$("$tmp" --version | sed -nE 's/.*\(([0-9a-f]+)\).*/\1/p')"
  tagc="$(git ls-remote https://github.com/Azure/bicep "refs/tags/$ver" | cut -c1-${#commit})"
  [ -n "$commit" ] && [ "$commit" = "$tagc" ] && ok "binary reports commit $commit = tag $ver" || bad "binary commit ${commit:-?} vs tag ${tagc:-?}"
fi

echo "== Python (PyPI)"
python3 - "$REQ" <<'PY' || fail=1
import json, re, sys, urllib.request
text = open(sys.argv[1]).read().replace("\\\n", " ")
bad = 0
for name, ver, sha in re.findall(r"^([A-Za-z0-9_.-]+)==(\S+)\s+--hash=sha256:([0-9a-f]{64})", text, re.M):
    data = json.load(urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{ver}/json", timeout=30))
    published = {u["digests"]["sha256"]: u["filename"] for u in data["urls"]}
    if sha in published:
        print(f"OK    {name}=={ver} ({published[sha]})")
    else:
        print(f"FAIL  {name}=={ver}: pinned hash not among PyPI files"); bad = 1
sys.exit(bad)
PY

echo
[ "$fail" -eq 0 ] && echo "All pins verified against upstream." || { echo "One or more pins FAILED verification."; exit 1; }
