"""ECDW Sprint 1 cost estimate from Microsoft's public Azure Retail Prices API.

Read-only. No Azure sign-in and no subscription data: it reads public list prices only.
List prices exclude discounts, credits and free grants.

Scenarios (R10): every item is priced for each scenario in cost-model.json, for example
the planned 48-hour window and a forgotten teardown (730 hours = one month).

Fail-closed exit codes (R15):
  0  every item priced with a validated meter, and the planned scenario is within --ceiling
     (and the forgotten scenario within --forgotten-ceiling, if given)
  2  usage error (for example, --ceiling missing)
  3  incomplete: any item without exactly one valid meter, any unit/date/currency problem,
     or an API failure. Totals are then NOT a valid estimate.
  4  complete, but a ceiling was exceeded

Meter validation (R16): a meter is accepted only if it is a USD Consumption price, its
effectiveStartDate is not in the future (the latest effective version per meter is used),
it is the first price tier, and its unitOfMeasure parses to the base unit the model
expects (for example '1 Hour', '1/Month', '1 GB/Month'). Multiplied units such as
'100 Hours' or '10K' are normalised to a per-base-unit price.

Meter selection (R16, G6 corrections):
  - match / exclude: regular expressions on API fields, all must hold.
  - regionPreference: ordered list of {field, pattern}. The first entry that any candidate
    satisfies is used, so a regional meter wins over a zonal or global one. Two candidates
    in the same entry are still ambiguous (exit 3).
  - When nothing matches, the report lists the rows the filter returned ("near misses"),
    with region and location, so the rule can be corrected from evidence.

Defender for Cloud applicability (G6): an item with requiresDefenderPlan is priced only if
the private inventory file passed with --defender-pricing shows that plan at Standard with
the same subPlan (and the named extension enabled, if any). It is "not applicable" (zero
cost) only when the plan is verifiably Free. It is INCOMPLETE when the file is missing,
unreadable or has no such plan, and when a plan listed in defenderCoverage is Standard with
a subPlan or billable extension that no item prices. Trial status is ignored on purpose:
the estimate always uses the paid meter.

Usage:
  python3 price-lab.py cost-model.json --ceiling 25 [--forgotten-ceiling 200]
                       [--defender-pricing ~/ecdw-private/inventory-<stamp>/defender-pricing.json]
                       [--json out.json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

API = "https://prices.azure.com/api/retail/prices"
EXIT_OK, EXIT_USAGE, EXIT_INCOMPLETE, EXIT_OVER = 0, 2, 3, 4
UNIT_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*([KM]?)\s*/?\s*(.*?)\s*$", re.I)
BASE_ALIASES = {"hour": "Hour", "hours": "Hour", "month": "Month", "months": "Month",
                "gb/month": "GB/Month", "gb": "GB", "day": "Day", "days": "Day", "": "Unit"}


class PricingError(Exception):
    pass


def fetch(odata_filter: str) -> list[dict]:
    url = f"{API}?currencyCode='USD'&$filter={urllib.parse.quote(odata_filter)}"
    rows: list[dict] = []
    pages = 0
    while url:
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                page = json.load(r)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise PricingError(f"Retail Prices API request failed: {exc}") from exc
        rows += page.get("Items", [])
        url = page.get("NextPageLink")
        pages += 1
        if pages > 100:
            raise PricingError("more than 100 result pages; filter too broad")
    return rows


def parse_unit(unit: str) -> tuple[float, str]:
    """'1 Hour' -> (1, 'Hour'); '100 Hours' -> (100, 'Hour'); '1/Month' -> (1, 'Month'); '10K' -> (10000, 'Unit')."""
    m = UNIT_RE.match(unit or "")
    if not m:
        raise PricingError(f"unrecognised unitOfMeasure {unit!r}")
    qty = float(m.group(1)) * {"": 1, "K": 1_000, "M": 1_000_000}[m.group(2).upper()]
    base = BASE_ALIASES.get(m.group(3).strip().lower())
    if base is None:
        raise PricingError(f"unrecognised unit base in {unit!r}")
    return qty, base


def meter_unit(item: dict, meter: dict) -> tuple[float, str]:
    """Parse the meter's unit, applying the item's documented unitInterpretation only on an exact match.

    Some meters publish a bare count ('1') whose billing period is stated only on the pricing
    page. unitInterpretation {"apiUnit": "1", "means": "Month", "meter": {field: exact value},
    "source": "..."} maps that exact string, and only for a meter whose listed fields all match
    exactly. Any other unit or meter is parsed and validated normally.
    """
    raw = (meter.get("unitOfMeasure") or "").strip()
    if interpretation_applies(item, meter):
        return 1.0, item["unitInterpretation"]["means"]
    return parse_unit(raw)


def interpretation_applies(item: dict, meter: dict) -> bool:
    """True only for the exact API unit AND a meter whose fields all equal the verified meter's."""
    ui = item.get("unitInterpretation")
    if not ui or (meter.get("unitOfMeasure") or "").strip() != ui["apiUnit"]:
        return False
    when = ui.get("meter") or {}
    return bool(when) and all(str(meter.get(k, "")) == v for k, v in when.items())


def _parse_date(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def select_meter(item: dict, rows: list[dict], now: datetime) -> tuple[dict | None, list[str], list[dict]]:
    """Return (meter, problems, candidates). meter is None unless exactly one valid meter remains."""
    problems: list[str] = []
    cand = [r for r in rows if r.get("type") == "Consumption" and r.get("currencyCode", "USD") == "USD"
            and not r.get("reservationTerm")]
    for field, pattern in item.get("match", {}).items():
        cand = [r for r in cand if re.search(pattern, str(r.get(field, "")), re.I)]
    for field, pattern in item.get("exclude", {}).items():
        cand = [r for r in cand if not re.search(pattern, str(r.get(field, "")), re.I)]
    cand = [r for r in cand if float(r.get("tierMinimumUnits", 0) or 0) == 0]
    prefs = item.get("regionPreference")
    if prefs:
        for pref in prefs:
            tier = [r for r in cand if re.search(pref["pattern"], str(r.get(pref["field"], "")), re.I)]
            if tier:
                cand = tier
                break
        else:
            cand = []

    effective, future = [], []
    for r in cand:
        try:
            (effective if _parse_date(r["effectiveStartDate"]) <= now else future).append(r)
        except (KeyError, ValueError):
            problems.append(f"meter {r.get('meterName')!r} has no valid effectiveStartDate")
    if future and not effective:
        problems.append("only future-dated prices matched")
    latest: dict[str, dict] = {}
    for r in effective:  # latest effective version per meter
        key = r.get("meterId") or r.get("meterName")
        if key not in latest or _parse_date(r["effectiveStartDate"]) > _parse_date(latest[key]["effectiveStartDate"]):
            latest[key] = r
    cand = list(latest.values())

    if len(cand) != 1:
        problems.append(f"{len(cand)} matching meters (need exactly 1)")
        return None, problems, cand
    meter = cand[0]
    try:
        _, base = meter_unit(item, meter)
        if base not in expected_units(item):
            problems.append(f"unit {meter.get('unitOfMeasure')!r} is not per {' or '.join(expected_units(item))}")
    except PricingError as exc:
        problems.append(str(exc))
    if problems:
        return None, problems, cand
    return meter, [], cand


def expected_units(item: dict) -> list[str]:
    u = item["expectedUnit"]
    return list(u) if isinstance(u, list) else [u]


def quantity(item: dict, hours: float, unit: str | None = None, scenario: str | None = None) -> float:
    """Units of `unit` (default: the item's expectedUnit) consumed during a lifetime of `hours`.

    Items with "usage" give a fixed quantity per scenario in base units (for example GB scanned),
    because metered usage does not scale with how long the resource exists.
    """
    count = item.get("count", 1)
    unit = unit or expected_units(item)[0]
    if "usage" in item:
        if scenario is None or scenario not in item["usage"]:
            raise PricingError(f"no usage quantity for scenario {scenario!r}")
        return float(item["usage"][scenario])
    if unit == "Hour":
        return count * hours
    if unit == "Month":
        return count * hours / 730
    if unit == "Day":
        return count * hours / 24
    if unit == "GB/Month":
        return item["gb"] * hours / 730
    if unit in ("GB", "Unit"):
        raise PricingError(f"unit {unit} needs a usage quantity per scenario")
    raise PricingError(f"no quantity rule for unit {unit}")


def unit_price(meter: dict, item: dict | None = None) -> float:
    per, _ = meter_unit(item or {}, meter)
    return float(meter["retailPrice"]) / per


CAND_KEYS = ("productName", "skuName", "meterName", "retailPrice", "unitOfMeasure", "effectiveStartDate",
             "armRegionName", "location")


def load_defender(path: str | None) -> tuple[dict | None, str | None]:
    """Read `az security pricing list` output. Returns ({name: plan}, error)."""
    if not path:
        return None, "Defender plan state not verified (pass --defender-pricing from the private inventory)"
    try:
        with open(path) as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"cannot read Defender pricing inventory: {exc.__class__.__name__}"
    rows = data.get("value", data) if isinstance(data, dict) else data
    if not isinstance(rows, list) or not all(isinstance(r, dict) and r.get("name") for r in rows):
        return None, "Defender pricing inventory has an unexpected shape"
    return {r["name"]: r for r in rows}, None


def _enabled_extensions(plan: dict) -> set[str]:
    return {e.get("name") for e in plan.get("extensions") or []
            if str(e.get("isEnabled")).lower() == "true"}


def applicability(req: dict, plans: dict | None, err: str | None) -> tuple[str, str]:
    """('price' | 'na' | 'unknown', reason)."""
    if plans is None:
        return "unknown", err or "Defender plan state not verified"
    plan = plans.get(req["name"])
    if plan is None:
        return "unknown", f"plan {req['name']} not in the Defender pricing inventory"
    tier = plan.get("pricingTier")
    if tier == "Free":
        return "na", f"{req['name']} is Free"
    if tier != "Standard":
        return "unknown", f"{req['name']} has unexpected pricingTier {tier!r}"
    if "subPlan" in req and plan.get("subPlan") != req["subPlan"]:
        return "na", f"{req['name']} subPlan is {plan.get('subPlan')}, item is for {req['subPlan']}"
    if "extension" in req and req["extension"] not in _enabled_extensions(plan):
        return "na", f"{req['name']} extension {req['extension']} is not enabled"
    return "price", f"{req['name']} Standard" + (f"/{plan.get('subPlan')}" if plan.get("subPlan") else "") + \
        (f" + {req['extension']}" if "extension" in req else "")


def coverage_problems(model: dict, plans: dict | None) -> list[str]:
    """Standard plans the lab's resources trigger, but that no applicable item prices."""
    cov = model.get("defenderCoverage", {})
    if not cov or plans is None:
        return []
    out = []
    for name, spec in cov.items():
        plan = plans.get(name)
        if plan is None:
            out.append(f"Defender plan {name} ({spec['reason']}) is missing from the inventory")
            continue
        if plan.get("pricingTier") != "Standard":
            continue
        items = [i for i in model["items"] if i.get("requiresDefenderPlan", {}).get("name") == name]
        base = [i for i in items if "extension" not in i["requiresDefenderPlan"]
                and applicability(i["requiresDefenderPlan"], plans, None)[0] == "price"]
        if not base:
            out.append(f"Defender plan {name} is Standard (subPlan {plan.get('subPlan')}) and {spec['reason']}, "
                       "but no cost item prices it")
        for ext in sorted(_enabled_extensions(plan) & set(spec.get("billableExtensions", []))):
            if not any(i["requiresDefenderPlan"].get("extension") == ext
                       and applicability(i["requiresDefenderPlan"], plans, None)[0] == "price" for i in items):
                out.append(f"Defender plan {name} has billable extension {ext} enabled, but no cost item prices it")
    return out


def estimate(model: dict, now: datetime, fetcher=fetch, defender_path: str | None = None) -> dict:
    scenarios = model["scenarios"]
    result = {"retrieved": now.isoformat(timespec="seconds"), "scenarios": scenarios, "items": [], "complete": True}
    plans, derr = load_defender(defender_path) if any("requiresDefenderPlan" in i for i in model["items"]) \
        or model.get("defenderCoverage") else (None, None)
    if plans is not None:
        result["defenderPlans"] = {n: {k: p.get(k) for k in ("pricingTier", "subPlan")} |
                                   {"extensionsEnabled": sorted(_enabled_extensions(p))}
                                   for n, p in plans.items() if n in model.get("defenderCoverage", {})}
    for item in model["items"]:
        entry = {"name": item["name"], "expectedUnit": " or ".join(expected_units(item)), "problems": [], "costs": {}}
        result["items"].append(entry)
        if "requiresDefenderPlan" in item:
            state, why = applicability(item["requiresDefenderPlan"], plans, derr)
            entry["applicability"] = why
            if state == "na":
                entry["notApplicable"] = True
                entry["costs"] = {k: {"quantity": 0, "cost": 0.0} for k in scenarios}
                continue
            if state == "unknown":
                entry["problems"] = [why]
                entry["candidates"] = []
                result["complete"] = False
                continue
        rows: list[dict] = []
        try:
            rows = fetcher(item["filter"])
            meter, problems, cands = select_meter(item, rows, now)
        except PricingError as exc:
            meter, problems, cands = None, [str(exc)], []
        entry["problems"] = problems
        entry["candidates"] = [{k: c.get(k) for k in CAND_KEYS} for c in cands[:8]]
        if not cands:
            entry["nearMisses"] = [{k: r.get(k) for k in CAND_KEYS} for r in rows
                                   if r.get("type") == "Consumption"][:10]
        if meter is None:
            result["complete"] = False
            continue
        p = unit_price(meter, item)
        _, base = meter_unit(item, meter)
        if interpretation_applies(item, meter):
            entry["unitNote"] = (f"API unit {item['unitInterpretation']['apiUnit']!r} read as per "
                                 f"{item['unitInterpretation']['means']} ({item['unitInterpretation']['source']})")
        entry["expectedUnit"] = base
        entry["meter"] = {k: meter.get(k) for k in ("productName", "skuName", "meterName", "meterId", "retailPrice",
                                                     "unitOfMeasure", "effectiveStartDate", "armRegionName", "location")}
        entry["unitPrice"] = p
        try:
            for key, sc in scenarios.items():
                q = quantity(item, sc["hours"], base, key)
                entry["costs"][key] = {"quantity": q, "cost": round(p * q, 4)}
        except PricingError as exc:
            entry.pop("meter")
            entry["costs"] = {}
            entry["problems"] = [str(exc)]
            result["complete"] = False
    for msg in coverage_problems(model, plans):
        result["items"].append({"name": "Defender coverage check", "expectedUnit": "-", "problems": [msg],
                                "costs": {}, "candidates": []})
        result["complete"] = False
    result["totals"] = {key: round(sum(i["costs"].get(key, {}).get("cost", 0) for i in result["items"]), 2)
                        for key in scenarios}
    return result


def render(result: dict, ceiling: float, forgotten_ceiling: float | None) -> str:
    sc = result["scenarios"]
    keys = list(sc)
    lines = [f"# ECDW Sprint 1 cost estimate — public list prices retrieved {result['retrieved']}", ""]
    lines += [f"- **{k}**: {sc[k]['hours']} h. {sc[k].get('description', '')}" for k in keys] + [""]
    lines.append("| Item | Meter (unit, effective from) | Price per base unit | " + " | ".join(f"{k} qty / USD" for k in keys) + " | Status |")
    lines.append("|---|---|---|" + "---|" * len(keys) + "---|")
    for i in result["items"]:
        if i.get("notApplicable"):
            lines.append(f"| {i['name']} | — | — | " + " | ".join("0" for _ in keys) + f" | n/a: {i['applicability']} |")
        elif "meter" in i:
            m = i["meter"]
            where = m.get("armRegionName") or m.get("location") or "no region"
            meter = f"{m['productName']} / {m['meterName']} [{where}] ({m['unitOfMeasure']}, {m['effectiveStartDate'][:10]})"
            cells = [f"{i['costs'][k]['quantity']:.3g} {i['expectedUnit']} / {i['costs'][k]['cost']:.2f}" for k in keys]
            status = "ok" + (f"; {i['unitNote']}" if i.get("unitNote") else "")
            lines.append(f"| {i['name']} | {meter} | {i['unitPrice']:.5f} | " + " | ".join(cells) + f" | {status} |")
        else:
            lines.append(f"| {i['name']} | — | — | " + " | ".join("—" for _ in keys) + f" | **INCOMPLETE**: {'; '.join(i['problems'])} |")
    lines.append("")
    if "defenderPlans" in result:
        lines.append("Defender for Cloud plan state (private inventory; trial status ignored, paid meters used):")
        lines += [f"- {n}: {p['pricingTier']}" + (f", subPlan {p['subPlan']}" if p.get("subPlan") else "") +
                  (f", extensions enabled: {', '.join(p['extensionsEnabled'])}" if p["extensionsEnabled"] else "")
                  for n, p in sorted(result["defenderPlans"].items())]
        lines.append("")
    for k in keys:
        lines.append(f"**{k} total: ${result['totals'][k]:.2f}**" + ("" if result["complete"] else " (INCOMPLETE; not a valid estimate)"))
    lines.append("")
    lines.append(f"Ceiling for the planned scenario: ${ceiling:.2f}" + (f"; forgotten-teardown ceiling: ${forgotten_ceiling:.2f}" if forgotten_ceiling is not None else ""))
    lines.append(f"\n**Verdict: {result['verdict']}**")
    bad = [i for i in result["items"] if "meter" not in i and not i.get("notApplicable")]
    if bad:
        lines += ["", "## Items needing review", ""]
        for i in bad:
            lines.append(f"- **{i['name']}** ({'; '.join(i['problems'])}). Candidates:")
            fmt = (lambda c: f"  - {c['productName']} / {c['skuName']} / {c['meterName']} [{c.get('armRegionName')!r}, "
                             f"{c.get('location')!r}] = {c['retailPrice']} per {c['unitOfMeasure']} "
                             f"(from {str(c['effectiveStartDate'])[:10]})")
            lines += [fmt(c) for c in i["candidates"]] or ["  - none"]
            if i.get("nearMisses"):
                lines.append("  - Rows the filter returned (near misses; none satisfied the rules):")
                lines += ["  " + fmt(c) for c in i["nearMisses"]]
    lines.append("\nPublic list prices, USD, pay-as-you-go. Assumptions are in cost-model.json.")
    return "\n".join(lines) + "\n"


def decide(result: dict, ceiling: float, forgotten_ceiling: float | None, planned_key: str, forgotten_key: str) -> int:
    if not result["complete"]:
        result["verdict"] = "INCOMPLETE: pricing could not be validated for every item"
        return EXIT_INCOMPLETE
    over = []
    if result["totals"][planned_key] > ceiling:
        over.append(f"{planned_key} ${result['totals'][planned_key]:.2f} > ceiling ${ceiling:.2f}")
    if forgotten_ceiling is not None and result["totals"][forgotten_key] > forgotten_ceiling:
        over.append(f"{forgotten_key} ${result['totals'][forgotten_key]:.2f} > ceiling ${forgotten_ceiling:.2f}")
    if over:
        result["verdict"] = "CEILING EXCEEDED: " + "; ".join(over)
        return EXIT_OVER
    result["verdict"] = f"WITHIN CEILING ({planned_key} ${result['totals'][planned_key]:.2f} ≤ ${ceiling:.2f})"
    return EXIT_OK


def main(argv: list[str] | None = None, fetcher=fetch, now: datetime | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--ceiling", type=float, required=True, help="approved USD ceiling for the planned scenario")
    ap.add_argument("--forgotten-ceiling", type=float, help="optional USD ceiling for the forgotten-teardown scenario")
    ap.add_argument("--defender-pricing", help="defender-pricing.json from the private sandbox inventory")
    ap.add_argument("--json", help="also write machine-readable results here")
    try:
        args = ap.parse_args(argv)
    except SystemExit:
        return EXIT_USAGE
    if args.ceiling <= 0:
        print("--ceiling must be positive", file=sys.stderr)
        return EXIT_USAGE
    model = json.load(open(args.model))
    planned, forgotten = model.get("plannedScenario", "planned"), model.get("forgottenScenario", "forgotten")
    if planned not in model["scenarios"] or forgotten not in model["scenarios"]:
        print("cost model must define the planned and forgotten scenarios", file=sys.stderr)
        return EXIT_USAGE
    result = estimate(model, now or datetime.now(timezone.utc), fetcher, args.defender_pricing)
    code = decide(result, args.ceiling, args.forgotten_ceiling, planned, forgotten)
    sys.stdout.write(render(result, args.ceiling, args.forgotten_ceiling))
    if args.json:
        json.dump(result, open(args.json, "w"), indent=2)
    return code


if __name__ == "__main__":
    sys.exit(main())
