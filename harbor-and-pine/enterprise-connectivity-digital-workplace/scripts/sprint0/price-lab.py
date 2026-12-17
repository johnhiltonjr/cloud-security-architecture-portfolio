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

Usage:
  python3 price-lab.py cost-model.json --ceiling 25 [--forgotten-ceiling 200] [--json out.json]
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
        _, base = parse_unit(meter.get("unitOfMeasure", ""))
        if base != item["expectedUnit"]:
            problems.append(f"unit {meter.get('unitOfMeasure')!r} is not per {item['expectedUnit']}")
    except PricingError as exc:
        problems.append(str(exc))
    if problems:
        return None, problems, cand
    return meter, [], cand


def quantity(item: dict, hours: float) -> float:
    """Units of item['expectedUnit'] consumed during a lifetime of `hours`."""
    count = item.get("count", 1)
    unit = item["expectedUnit"]
    if unit == "Hour":
        return count * hours
    if unit == "Month":
        return count * hours / 730
    if unit == "Day":
        return count * hours / 24
    if unit == "GB/Month":
        return item["gb"] * hours / 730
    raise PricingError(f"no quantity rule for unit {unit}")


def unit_price(meter: dict) -> float:
    per, _ = parse_unit(meter["unitOfMeasure"])
    return float(meter["retailPrice"]) / per


def estimate(model: dict, now: datetime, fetcher=fetch) -> dict:
    scenarios = model["scenarios"]
    result = {"retrieved": now.isoformat(timespec="seconds"), "scenarios": scenarios, "items": [], "complete": True}
    for item in model["items"]:
        entry = {"name": item["name"], "expectedUnit": item["expectedUnit"], "problems": [], "costs": {}}
        try:
            meter, problems, cands = select_meter(item, fetcher(item["filter"]), now)
        except PricingError as exc:
            meter, problems, cands = None, [str(exc)], []
        entry["problems"] = problems
        entry["candidates"] = [{k: c.get(k) for k in ("productName", "skuName", "meterName", "retailPrice",
                                                      "unitOfMeasure", "effectiveStartDate")} for c in cands[:8]]
        if meter is None:
            result["complete"] = False
        else:
            p = unit_price(meter)
            entry["meter"] = {k: meter.get(k) for k in ("productName", "skuName", "meterName", "meterId", "retailPrice",
                                                         "unitOfMeasure", "effectiveStartDate", "armRegionName")}
            entry["unitPrice"] = p
            for key, sc in scenarios.items():
                q = quantity(item, sc["hours"])
                entry["costs"][key] = {"quantity": q, "cost": round(p * q, 4)}
        result["items"].append(entry)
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
        if "meter" in i:
            m = i["meter"]
            meter = f"{m['productName']} / {m['meterName']} ({m['unitOfMeasure']}, {m['effectiveStartDate'][:10]})"
            cells = [f"{i['costs'][k]['quantity']:.3g} {i['expectedUnit']} / {i['costs'][k]['cost']:.2f}" for k in keys]
            lines.append(f"| {i['name']} | {meter} | {i['unitPrice']:.5f} | " + " | ".join(cells) + " | ok |")
        else:
            lines.append(f"| {i['name']} | — | — | " + " | ".join("—" for _ in keys) + f" | **INCOMPLETE**: {'; '.join(i['problems'])} |")
    lines.append("")
    for k in keys:
        lines.append(f"**{k} total: ${result['totals'][k]:.2f}**" + ("" if result["complete"] else " (INCOMPLETE; not a valid estimate)"))
    lines.append("")
    lines.append(f"Ceiling for the planned scenario: ${ceiling:.2f}" + (f"; forgotten-teardown ceiling: ${forgotten_ceiling:.2f}" if forgotten_ceiling is not None else ""))
    lines.append(f"\n**Verdict: {result['verdict']}**")
    bad = [i for i in result["items"] if "meter" not in i]
    if bad:
        lines += ["", "## Items needing review", ""]
        for i in bad:
            lines.append(f"- **{i['name']}** ({'; '.join(i['problems'])}). Candidates:")
            lines += [f"  - {c['productName']} / {c['skuName']} / {c['meterName']} = {c['retailPrice']} per {c['unitOfMeasure']} "
                      f"(from {str(c['effectiveStartDate'])[:10]})" for c in i["candidates"]] or ["  - none"]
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
    result = estimate(model, now or datetime.now(timezone.utc), fetcher)
    code = decide(result, args.ceiling, args.forgotten_ceiling, planned, forgotten)
    sys.stdout.write(render(result, args.ceiling, args.forgotten_ceiling))
    if args.json:
        json.dump(result, open(args.json, "w"), indent=2)
    return code


if __name__ == "__main__":
    sys.exit(main())
