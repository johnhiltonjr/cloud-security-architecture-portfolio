#!/usr/bin/env bash
# Harbor & Pine consolidation — READ-ONLY archive inventory (metadata only).
#
# Lists structure, file types, tests and sensitive-file LOCATIONS for each archived
# project. It never prints file contents, commit messages, remotes or Git history.
# It does not modify, move, commit or upload anything.
#
# Usage (on Beehive):
#   bash inventory-archive.sh ~/archive/projects/opa-rego-lab [more paths...] > ~/archive-inventory-$(date +%Y%m%d).md
# Review the output, then share only the Markdown report (not the archives).
set -uo pipefail
export LC_ALL=C

SENSITIVE='(\.tfstate(\.backup)?$|\.tfplan$|(^|/)tfplan$|\.tfvars$|(^|/)\.env(\..*)?$|\.pem$|\.pfx$|\.p12$|\.key$|id_rsa|id_ed25519|credentials|secrets?\.|kubeconfig|\.publishsettings$|terraform\.rc$|\.terraformrc$)'
PRUNE=(-path '*/.git' -o -path '*/.terraform' -o -path '*/node_modules' -o -path '*/.venv' -o -path '*/__pycache__')

echo "# Archive inventory (metadata only)"
echo
echo "Generated: $(date '+%Y-%m-%d %H:%M %Z') on $(hostname -s). No file contents or Git history are included."

for dir in "$@"; do
  dir="${dir%/}"
  name="$(basename "$dir")"
  echo; echo "## $name"; echo
  [ -d "$dir" ] || { echo "_Not found: ${dir}_"; continue; }

  if git -C "$dir" rev-parse --git-dir >/dev/null 2>&1; then
    echo "- Git repository: yes"
    echo "- Commits: $(git -C "$dir" rev-list --all --count 2>/dev/null)"
    echo "- Last commit date: $(git -C "$dir" log -1 --format=%ad --date=short 2>/dev/null)"
    echo "- Local branches: $(git -C "$dir" for-each-ref --format='%(refname:short)' refs/heads | paste -sd, -)"
    dirty="$(git -C "$dir" status --porcelain 2>/dev/null | wc -l | tr -d ' ')"
    echo "- Uncommitted changes: $dirty file(s) (names not listed)"
  else
    echo "- Git repository: no"
  fi
  echo "- Total files (excluding .git, .terraform, venvs): $(find "$dir" \( "${PRUNE[@]}" \) -prune -o -type f -print | wc -l | tr -d ' ')"
  echo "- Size: $(du -sh "$dir" 2>/dev/null | cut -f1)"

  echo; echo "### Top-level structure (depth 2, directories only)"; echo; echo '```text'
  find "$dir" -mindepth 1 -maxdepth 2 \( "${PRUNE[@]}" \) -prune -o -type d -print | sed "s|^$dir/||" | sort
  echo '```'

  echo; echo "### File types"; echo
  echo "| Extension | Count |"; echo "|---|---|"
  find "$dir" \( "${PRUNE[@]}" \) -prune -o -type f -print | sed -E 's|.*/||; s|^[^.]*$|(none)|; s|.*\.||' \
    | sort | uniq -c | sort -rn | head -15 | awk '{print "| " $2 " | " $1 " |"}'

  echo; echo "### Tests and policy source (path, size, line count)"; echo
  echo "| Path | Bytes | Lines |"; echo "|---|---|---|"
  find "$dir" \( "${PRUNE[@]}" \) -prune -o -type f \( -name '*_test.rego' -o -name '*.rego' -o -name 'test_*.py' -o -name '*_test.py' -o -name 'conftest.py' -o -name 'Test-*.ps1' -o -name '*.tftest.hcl' \) -print \
    | sort | while read -r f; do echo "| ${f#$dir/} | $(wc -c <"$f" | tr -d ' ') | $(wc -l <"$f" | tr -d ' ') |"; done

  echo; echo "### Sensitive-file locations (NOT to be shared)"; echo
  hits="$(find "$dir" -path '*/.git' -prune -o -type f -print | grep -Ei "$SENSITIVE" | sed "s|^$dir/||" | sort)"
  if [ -n "$hits" ]; then echo '```text'; echo "$hits"; echo '```'; else echo "_None matched the sensitive-file patterns._"; fi
  [ -d "$dir/.terraform" ] && echo "- Note: a \`.terraform/\` provider cache exists (excluded from counts)."
done
