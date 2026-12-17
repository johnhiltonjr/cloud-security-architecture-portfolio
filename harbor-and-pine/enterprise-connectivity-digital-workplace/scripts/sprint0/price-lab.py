"""ECDW Sprint 1 cost estimate from Microsoft's public Azure Retail Prices API.

No Azure sign-in and no subscription data: it only reads public list prices.
List prices exclude discounts, credits and free-tier grants; your actual bill can be
lower (for example, free-account VM hours) but should not be assumed to be.

Usage:
  python3 price-lab.py cost-model.json            # writes a Markdown table to stdout
  python3 price-lab.py cost-model.json --ceiling 25

Every price row used is printed with its meter name and effective date so the estimate
is auditable. Items with zero or several matching meters are flagged REVIEW; fix the
item's match pattern in cost-model.json rather than guessing a number.
"""
import argparse
import json
import re
import sys
import urllib.parse
import urllib.request
from datetime import date

API = "https://prices.azure.com/api/retail/prices"


def fetch(odata_filter: str) -> list[dict]:
    url = f"{API}?currencyCode='USD'&$filter={urllib.parse.quote(odata_filter)}"
    rows = []
    while url:
        with urllib.request.urlopen(url, timeout=30) as r:
            page = json.load(r)
        rows += page.get("Items", [])
        url = page.get("NextPageLink")
    return rows


def pick(item: dict) -> tuple[list[dict], dict | None]:
    rows = [r for r in fetch(item["filter"]) if r.get("type") == "Consumption"]
    for field, pattern in item.get("match", {}).items():
        rows = [r for r in rows if re.search(pattern, str(r.get(field, "")), re.I)]
    for field, pattern in item.get("exclude", {}).items():
        rows = [r for r in rows if not re.search(pattern, str(r.get(field, "")), re.I)]
    # Tiered meters: keep the first tier (lowest tierMinimumUnits) per meter.
    by_meter = {}
    for r in sorted(rows, key=lambda r: r.get("tierMinimumUnits", 0)):
        by_meter.setdefault((r["meterId"], r.get("armRegionName")), r)
    rows = list(by_meter.values())
    return rows, (rows[0] if len(rows) == 1 else None)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--ceiling", type=float, help="approved lab ceiling in USD")
    args = ap.parse_args()
    model = json.load(open(args.model))

    print(f"# ECDW Sprint 1 cost estimate — list prices retrieved {date.today().isoformat()}\n")
    print(f"Scenario: {model['scenario']}\n")
    print("| Item | Meter used | Unit price | Unit | Quantity | Estimate (USD) | Status |")
    print("|---|---|---|---|---|---|---|")
    total, review = 0.0, []
    for item in model["items"]:
        rows, row = pick(item)
        if row is None:
            review.append((item["name"], rows))
            print(f"| {item['name']} | — | — | — | {item['quantity']} {item['quantityUnit']} | — | REVIEW ({len(rows)} matches) |")
            continue
        cost = row["retailPrice"] * item["quantity"]
        total += cost
        print(f"| {item['name']} | {row['productName']} / {row['meterName']} | {row['retailPrice']:.4f} | "
              f"{row['unitOfMeasure']} | {item['quantity']} {item['quantityUnit']} | {cost:.2f} | ok |")
    print(f"\n**Estimated total (excluding REVIEW items): ${total:.2f}**")
    if args.ceiling is not None:
        verdict = "within" if total <= args.ceiling and not review else "NOT confirmed within"
        print(f"\nApproved ceiling ${args.ceiling:.2f}: estimate is **{verdict}** the ceiling.")
    if review:
        print("\n## Items needing review\n")
        for name, rows in review:
            print(f"- **{name}**: candidate meters:")
            for r in rows[:10]:
                print(f"  - {r['serviceName']} / {r['productName']} / {r['skuName']} / {r['meterName']} = "
                      f"{r['retailPrice']} per {r['unitOfMeasure']} ({r['armRegionName']}, from {r['effectiveStartDate'][:10]})")
    print("\nAssumptions are in cost-model.json. Prices are public list prices, USD, pay-as-you-go.")
    return 1 if review else 0


if __name__ == "__main__":
    sys.exit(main())
