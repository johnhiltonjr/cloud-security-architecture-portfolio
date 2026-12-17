"""Turn the private raw sandbox inventory into a publishable summary.

Reads the JSON files written by inventory-sandbox.sh and writes:
  <out>/inventory-summary.md   — tables with identifiers masked
  <out>/existing-prefixes.txt  — VNet address prefixes for validate-plan.py / pytest
Review both files before committing. The script masks GUIDs, e-mail addresses and
full resource IDs, but a human must still check names and tags for anything sensitive.

Usage: python3 sanitize-inventory.py <raw_dir> <out_dir>
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

GUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
# Built-in policy and role definitions use public, well-known GUIDs; keep those readable.
PUBLIC_PREFIXES = ("/providers/Microsoft.Authorization/policyDefinitions/",
                   "/providers/Microsoft.Authorization/policySetDefinitions/",
                   "/providers/Microsoft.Authorization/roleDefinitions/")


def mask(text) -> str:
    text = "" if text is None else str(text)
    if text.startswith(PUBLIC_PREFIXES):
        return text
    text = EMAIL.sub("<email>", text)
    return GUID.sub("<guid>", text)


def scope_label(scope: str) -> str:
    s = (scope or "").lower()
    if "/managementgroups/" in s:
        return "management group: " + mask(scope.rsplit("/", 1)[-1])
    if "/resourcegroups/" in s:
        return "resource group: " + scope.split("/resourceGroups/", 1)[-1].split("/")[0]
    if s.startswith("/subscriptions/"):
        return "subscription (this)"
    return mask(scope)


def load(raw: Path, name: str):
    p = raw / f"{name}.json"
    if not p.exists() or p.stat().st_size == 0:
        return None
    data = json.loads(p.read_text())
    return data.get("data", data) if isinstance(data, dict) and "data" in data else data


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(mask(c).replace("|", "/") for c in r) + " |" for r in rows]
    return "\n".join(out) if rows else "_None found._"


def main(raw: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    md = ["# Sandbox inventory — sanitized summary", ""]
    acct = load(raw, "account") or {}
    md += [f"- Subscription: `{acct.get('name', '?')}` (ID masked)",
           f"- Captured from: `{raw.name}`", "- Method: read-only Azure CLI and Resource Graph (`inventory-sandbox.sh`)", ""]

    report_path = raw / "collection-report.json"
    entries = json.loads(report_path.read_text()) if report_path.exists() else []
    bad = [e for e in entries if e.get("status") != "ok"]
    verdict = ("**COMPLETE**: every collection succeeded" if entries and not bad else
               "**INCOMPLETE**: sections below may be missing data" if entries else
               "**UNKNOWN**: no collection report found")
    md += ["## 0. Collection completeness", "", f"Result: {verdict}.", "", table(
        ["Collection", "Status", "Records", "Detail"],
        [[e["name"], e["status"], "-" if e.get("records") is None else str(e["records"]),
          (e.get("detail") or "")[:120]] for e in entries]), ""]

    mg = load(raw, "mg-ancestry") or []
    chain = (mg[0].get("mgChain") if mg else None) or []
    md += ["## 1. Management-group placement", "",
           " → ".join(mask(c.get("displayName") or c.get("name")) for c in reversed(chain)) or "_Not returned._", ""]

    rgs = load(raw, "resource-groups") or []
    res = load(raw, "resources") or []
    per_rg = Counter(r.get("resourceGroup", "").lower() for r in res)
    md += ["## 2. Resource groups", "", table(
        ["Resource group", "Location", "Resources", "owner tag", "managedBy tag"],
        [[g["name"], g.get("location"), str(per_rg.get(g["name"].lower(), 0)),
          (g.get("tags") or {}).get("owner", "—"), (g.get("tags") or {}).get("managedBy", "—")] for g in rgs]), ""]
    md += ["## 3. Resources by type", "", table(
        ["Type", "Count"], [[t, str(c)] for t, c in Counter(r["type"] for r in res).most_common()]), ""]

    vnets = load(raw, "vnets") or []
    prefixes = []
    rows = []
    for v in vnets:
        space = v.get("addressSpace") or []
        prefixes += space
        rows.append([v["name"], v["resourceGroup"], ", ".join(space), str(len(v.get("subnets") or [])),
                     str(len(v.get("peerings") or []))])
    md += ["## 4. Virtual networks (existing condition — do not modify)", "",
           table(["VNet", "Resource group", "Address space", "Subnets", "Peerings"], rows), ""]
    nw = load(raw, "network-watchers") or []
    md += [f"Network Watcher instances: {', '.join(n['name'] + ' (' + n['resourceGroup'] + ')' for n in nw) or 'none'}. "
           "Record this so ECDW teardown never deletes a pre-existing watcher.", ""]

    pa = load(raw, "policy-assignments") or []
    md += ["## 5. Policy assignments that apply (including inherited)", "", table(
        ["Assignment", "Scope", "Enforcement", "Not-scopes", "Definition"],
        [[a.get("displayName") or a.get("name"), scope_label(a.get("scope", "")),
          a.get("enforcementMode", "Default"), str(len(a.get("notScopes") or [])),
          a.get("policyDefinitionId") or ""]
         for a in pa]), ""]
    ex = load(raw, "policy-exemptions") or []
    md += ["### Exemptions", "", table(["Exemption", "Scope", "Category", "Expires"],
           [[e.get("displayName") or e.get("name"), scope_label(e.get("scope", "") or e.get("id", "")),
             e.get("exemptionCategory"), e.get("expiresOn") or "never"] for e in ex]), ""]

    dp = load(raw, "defender-pricing")
    dp = dp.get("value", dp) if isinstance(dp, dict) else (dp or [])
    md += ["## 6. Defender for Cloud plans", "", table(
        ["Plan", "Tier", "Sub-plan", "Enabled extensions"],
        [[p.get("name"), p.get("pricingTier"), p.get("subPlan") or "—",
          ", ".join(x["name"] for x in (p.get("extensions") or []) if str(x.get("isEnabled")).lower() == "true") or "—"]
         for p in dp]), ""]

    ra = load(raw, "my-role-assignments") or []
    md += ["## 7. Caller role assignments", "", table(
        ["Role", "Scope"], [[r.get("roleDefinitionName"), scope_label(r.get("scope", ""))] for r in ra]), ""]
    bud = load(raw, "budgets") or []
    md += ["## 8. Budgets", "", table(["Budget", "Amount", "Time grain"],
           [[b.get("name"), str(b.get("amount")), b.get("timeGrain")] for b in bud]), ""]
    locks = load(raw, "locks") or []
    md += ["## 9. Resource locks", "", table(["Lock", "Level"], [[l.get("name"), l.get("level")] for l in locks]), ""]

    (out / "inventory-summary.md").write_text("\n".join(md) + "\n")
    (out / "existing-prefixes.txt").write_text(
        "# VNet address prefixes in the sandbox (from sanitized inventory)\n"
        f"# vnets collection status: {next((e['status'] for e in entries if e['name'] == 'vnets'), 'unknown')}\n"
        + "\n".join(sorted(set(prefixes))) + "\n")
    print(f"Wrote {out/'inventory-summary.md'} and {out/'existing-prefixes.txt'}. Review before committing.")
    if not entries or bad:
        print("WARNING: inventory is not complete; do not treat absent rows as proof of absence.", file=sys.stderr)
        sys.exit(3)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
