"""Static Azure Policy applicability analysis for the planned ECDW resource group (R11).

Offline and read-only: works on the private raw inventory produced by
inventory-sandbox.sh (account, mg-ancestry, policy-assignments, policy-exemptions,
policy-definitions). It does NOT prove enforcement or compliance (that needs
Policy Insights states after deployment; see R12). It answers, per assignment and
initiative member, whether the policy would be in scope for the target resource group
and with what effect.

Classification (one per assignment / member):
  OUT_OF_SCOPE   assignment scope is not the RG, its subscription or an ancestor MG
  EXCLUDED       a notScope covers the RG
  EXEMPT         an unexpired exemption at the RG or an ancestor scope covers it
  NOT_ENFORCED   enforcementMode = DoNotEnforce (evaluated, never blocks or remediates)
  DISABLED       resolved effect is Disabled
  AUDIT          Audit / AuditIfNotExists (reports only)
  ENFORCING      Deny / DenyAction / Modify / Append / DeployIfNotExists (can block or change)
  NEEDS_REVIEW   anything that couldn't be resolved: missing definition, unresolvable effect
                 expression, unknown MG ancestry, resourceSelectors / overrides, or an
                 exemption scoped below the RG

Fail-closed: exit code 3 if any NEEDS_REVIEW row exists or an input is missing/incomplete.

Usage:
  python3 policy_applicability.py <raw_inventory_dir> --resource-group rg-hp-ecdw-scus-01 \
      [--planned-types planned-resource-types.txt] [--json out.json] > applicability.md
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ENFORCING = {"deny", "denyaction", "modify", "append", "deployifnotexists"}
AUDITING = {"audit", "auditifnotexists"}
PARAM_EXPR = re.compile(r"^\[\s*parameters\(\s*'([^']+)'\s*\)\s*\]$", re.I)
GUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
BUILTIN_PREFIXES = ("/providers/microsoft.authorization/policydefinitions/",
                    "/providers/microsoft.authorization/policysetdefinitions/")


def _load(raw: Path, name: str):
    p = raw / f"{name}.json"
    if not p.exists():
        return None
    d = json.loads(p.read_text())
    return d.get("data", d) if isinstance(d, dict) and "data" in d and "definitions" not in d else d


def _mask(text: str) -> str:
    t = text or ""
    return t if t.lower().startswith(BUILTIN_PREFIXES) else GUID.sub("<guid>", t)


def _props(obj: dict) -> dict:
    return obj.get("properties", obj) if isinstance(obj, dict) else {}


def _is_prefix(scope: str, target: str) -> bool:
    s, t = scope.lower().rstrip("/"), target.lower().rstrip("/")
    return t == s or t.startswith(s + "/")


def resolve_value(value, *param_layers: dict):
    """Resolve "[parameters('x')]" through successive parameter layers (inner to outer).
    Each layer maps name -> {"value": ...} or {"defaultValue": ...}. Returns (value, ok)."""
    for layer in param_layers:
        if not isinstance(value, str):
            return value, True
        m = PARAM_EXPR.match(value)
        if not m:
            return value, not value.startswith("[")
        entry = (layer or {}).get(m.group(1))
        if entry is None:
            continue
        value = entry.get("value", entry.get("defaultValue"))
    if isinstance(value, str) and value.startswith("["):
        return value, False
    return value, value is not None


def type_conditions(rule) -> set[str]:
    """Collect resource types the rule names via field 'type' (heuristic; used only as a hint)."""
    found: set[str] = set()

    def walk(n):
        if isinstance(n, dict):
            if str(n.get("field", "")).lower() == "type":
                for k in ("equals", "like", "in"):
                    v = n.get(k)
                    if isinstance(v, str):
                        found.add(v.lower())
                    elif isinstance(v, list):
                        found.update(str(x).lower() for x in v)
            for v in n.values():
                walk(v)
        elif isinstance(n, list):
            for v in n:
                walk(v)

    walk(rule)
    return found


def _type_hint(rule, planned: set[str]) -> str:
    types = type_conditions((rule or {}).get("if", {}))
    if not types:
        return "any type"
    hits = {t for t in types for p in planned if t == p or (t.endswith("*") and p.startswith(t[:-1]))}
    return ("targets planned: " + ", ".join(sorted(hits))) if hits else "no planned type matched (heuristic)"


def analyse(raw: Path, resource_group: str, planned: set[str], now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    problems: list[str] = []
    account = _load(raw, "account") or {}
    sub = account.get("id")
    if not sub:
        raise SystemExit("account.json missing: run inventory-sandbox.sh first")
    rg_scope = f"/subscriptions/{sub}/resourceGroups/{resource_group}"

    report = {}
    rp = raw / "collection-report.json"
    if rp.exists():
        report = {e["name"]: e["status"] for e in json.loads(rp.read_text())}
    for needed in ("mg-ancestry", "policy-assignments", "policy-exemptions", "policy-definitions"):
        if report.get(needed) != "ok":
            problems.append(f"input '{needed}' is {report.get(needed, 'missing')}")

    mg = _load(raw, "mg-ancestry") or []
    chain = (mg[0].get("mgChain") if mg else None) or []
    mg_names = {str(c.get("name", "")).lower() for c in chain}
    assignments = _load(raw, "policy-assignments") or []
    exemptions = _load(raw, "policy-exemptions") or []
    defs = ((_load(raw, "policy-definitions") or {}).get("definitions")) or {}

    def in_scope(scope: str) -> str | None:
        s = (scope or "").lower()
        m = re.match(r"^/providers/microsoft\.management/managementgroups/([^/]+)$", s)
        if m:
            if not chain:
                return None  # unknown ancestry
            return "yes" if m.group(1) in mg_names else "no"
        return "yes" if _is_prefix(s, rg_scope) else "no"

    rows = []
    for a in assignments:
        ap = _props(a)
        aid = a.get("id", "")
        name = ap.get("displayName") or a.get("name", "")
        base = {"assignment": name, "assignmentScope": ap.get("scope") or a.get("scope", ""),
                "enforcementMode": ap.get("enforcementMode", "Default")}
        scope_ok = in_scope(base["assignmentScope"])
        if scope_ok == "no":
            rows.append({**base, "member": "—", "effect": "—", "types": "—", "class": "OUT_OF_SCOPE",
                         "reason": "assignment scope is not the RG, its subscription or an ancestor MG"})
            continue
        if scope_ok is None:
            rows.append({**base, "member": "—", "effect": "?", "types": "?", "class": "NEEDS_REVIEW",
                         "reason": "management-group ancestry unknown"})
            continue
        not_scopes = ap.get("notScopes") or a.get("notScopes") or []
        if any(_is_prefix(ns, rg_scope) for ns in not_scopes):
            rows.append({**base, "member": "—", "effect": "—", "types": "—", "class": "EXCLUDED",
                         "reason": "a notScope covers the resource group"})
            continue
        if ap.get("resourceSelectors") or ap.get("overrides"):
            review_note = "assignment uses resourceSelectors/overrides; verify manually"
        else:
            review_note = ""

        pdid = ap.get("policyDefinitionId") or a.get("policyDefinitionId", "")
        d = defs.get(pdid.lower())
        if d is None:
            rows.append({**base, "member": _mask(pdid), "effect": "?", "types": "?", "class": "NEEDS_REVIEW",
                         "reason": "definition not collected"})
            continue
        a_params = ap.get("parameters") or a.get("parameters") or {}
        dprops = _props(d)
        if dprops.get("policyDefinitions") is not None:   # initiative
            members = [(m, defs.get(str(m.get("policyDefinitionId", "")).lower())) for m in dprops["policyDefinitions"]]
            set_params = dprops.get("parameters") or {}
        else:
            members = [(None, d)]
            set_params = {}

        for ref, mdef in members:
            ref_id = (ref or {}).get("policyDefinitionReferenceId", "")
            label = (_props(mdef).get("displayName") if mdef else None) or ref_id or "—"
            if mdef is None:
                rows.append({**base, "member": label, "effect": "?", "types": "?", "class": "NEEDS_REVIEW",
                             "reason": "initiative member definition not collected"})
                continue
            mprops = _props(mdef)
            rule = mprops.get("policyRule") or {}
            raw_effect = (rule.get("then") or {}).get("effect")
            if ref is None:
                layers = [a_params, mprops.get("parameters") or {}]
            else:
                # member param -> (initiative param via ref.parameters) -> assignment value / initiative default
                ref_params = ref.get("parameters") or {}
                m_param = PARAM_EXPR.match(raw_effect) if isinstance(raw_effect, str) else None
                if m_param and m_param.group(1) in ref_params:
                    raw_effect = ref_params[m_param.group(1)].get("value")
                    layers = [a_params, set_params]
                else:
                    layers = [mprops.get("parameters") or {}]
            effect, ok = resolve_value(raw_effect, *layers)
            eff = str(effect).lower() if ok else ""
            exempt = None
            for e in exemptions:
                ep = _props(e)
                if str(ep.get("policyAssignmentId", "")).lower() != aid.lower():
                    continue
                exp = ep.get("expiresOn")
                if exp and datetime.fromisoformat(exp.replace("Z", "+00:00")) <= now:
                    continue
                refs = ep.get("policyDefinitionReferenceIds") or []
                if ref_id and refs and ref_id not in refs:
                    continue
                escope = ep.get("scope") or e.get("id", "").split("/providers/Microsoft.Authorization/policyExemptions/")[0]
                if _is_prefix(escope, rg_scope):
                    exempt = f"exemption ({ep.get('exemptionCategory', '?')})"
                elif _is_prefix(rg_scope, escope):
                    exempt = "REVIEW: exemption on a resource inside the RG"
            row = {**base, "member": label, "effect": str(effect) if ok else f"unresolved: {raw_effect}",
                   "types": _type_hint(rule, planned)}
            if not ok:
                row.update({"class": "NEEDS_REVIEW", "reason": "effect expression could not be resolved"})
            elif exempt and exempt.startswith("REVIEW"):
                row.update({"class": "NEEDS_REVIEW", "reason": exempt})
            elif exempt:
                row.update({"class": "EXEMPT", "reason": exempt})
            elif base["enforcementMode"] == "DoNotEnforce":
                row.update({"class": "NOT_ENFORCED", "reason": "enforcementMode DoNotEnforce"})
            elif eff == "disabled":
                row.update({"class": "DISABLED", "reason": "effect Disabled"})
            elif eff in AUDITING:
                row.update({"class": "AUDIT", "reason": "reports non-compliance only"})
            elif eff in ENFORCING:
                row.update({"class": "ENFORCING", "reason": "can block or change resources"})
            else:
                row.update({"class": "NEEDS_REVIEW", "reason": f"unrecognised effect {effect!r}"})
            if review_note and row["class"] not in ("NEEDS_REVIEW",):
                row.update({"class": "NEEDS_REVIEW", "reason": review_note})
            rows.append(row)

    complete = not problems and not any(r["class"] == "NEEDS_REVIEW" for r in rows)
    return {"resourceGroup": resource_group, "rows": rows, "problems": problems, "complete": complete,
            "plannedTypes": sorted(planned), "generated": now.isoformat(timespec="seconds")}


def render(result: dict) -> str:
    out = [f"# Policy applicability — `{result['resourceGroup']}` (static analysis)", "",
           f"Generated {result['generated']}. **This is applicability, not enforcement or compliance evidence** "
           "(see the R12 evidence model).", ""]
    if result["problems"]:
        out += ["**Inputs incomplete:** " + "; ".join(result["problems"]), ""]
    out += ["| Assignment | Scope | Member policy | Effect | Enforcement mode | Resource types | Class | Reason |",
            "|---|---|---|---|---|---|---|---|"]
    for r in result["rows"]:
        out.append("| " + " | ".join(_mask(str(r[k])).replace("|", "/") for k in
                   ("assignment", "assignmentScope", "member", "effect", "enforcementMode", "types", "class", "reason")) + " |")
    counts = {}
    for r in result["rows"]:
        counts[r["class"]] = counts.get(r["class"], 0) + 1
    out += ["", "Summary: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())),
            "", f"**Result: {'COMPLETE' if result['complete'] else 'NEEDS REVIEW: do not rely on this until resolved'}**"]
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("raw_dir")
    ap.add_argument("--resource-group", required=True)
    ap.add_argument("--planned-types", default=str(Path(__file__).with_name("planned-resource-types.txt")))
    ap.add_argument("--json")
    args = ap.parse_args(argv)
    planned = {l.strip().lower() for l in Path(args.planned_types).read_text().splitlines()
               if l.strip() and not l.startswith("#")}
    result = analyse(Path(args.raw_dir), args.resource_group, planned)
    sys.stdout.write(render(result))
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=2))
    return 0 if result["complete"] else 3


if __name__ == "__main__":
    sys.exit(main())
