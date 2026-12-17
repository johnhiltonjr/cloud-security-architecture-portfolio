"""Tests for price-lab.py (R10 scenarios, R15 fail-closed exit codes, R16 unit/date validation).

Prices in these tests are synthetic fixtures, not Azure prices.
"""
import importlib.util
import io
import json
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("price_lab", SCRIPTS / "price-lab.py")
pl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pl)

NOW = datetime(2026, 12, 17, 18, 0, tzinfo=timezone.utc)


def row(meter, price, unit, start="2026-01-01T00:00:00Z", **kw):
    base = {"type": "Consumption", "currencyCode": "USD", "meterId": meter, "meterName": meter,
            "productName": kw.pop("productName", "P"), "skuName": kw.pop("skuName", "S"),
            "retailPrice": price, "unitOfMeasure": unit, "effectiveStartDate": start,
            "tierMinimumUnits": 0, "armRegionName": "southcentralus"}
    base.update(kw)
    return base


MODEL = {
    "scenarios": {"planned": {"hours": 48}, "forgotten": {"hours": 730}},
    "items": [
        {"name": "vm", "filter": "vm", "expectedUnit": "Hour", "count": 2},
        {"name": "disk", "filter": "disk", "expectedUnit": "Month", "count": 2},
        {"name": "blob", "filter": "blob", "expectedUnit": "GB/Month", "gb": 1},
    ],
}
GOOD = {
    "vm": [row("vm", 0.01, "1 Hour")],
    "disk": [row("disk", 2.0, "1/Month")],
    "blob": [row("blob", 0.02, "1 GB/Month")],
}


def run(tmp_path, rows=GOOD, model=MODEL, args=("--ceiling", "10")):
    p = tmp_path / "model.json"
    p.write_text(json.dumps(model))
    out = io.StringIO()
    with redirect_stdout(out):
        code = pl.main([str(p), *args, "--json", str(tmp_path / "r.json")], fetcher=lambda f: rows[f], now=NOW)
    return code, out.getvalue(), json.loads((tmp_path / "r.json").read_text())


# ---------------- R10: both scenarios
def test_planned_and_forgotten_scenarios_are_both_priced(tmp_path):
    code, text, r = run(tmp_path)
    assert code == 0
    vm, disk, blob = r["items"]
    assert vm["costs"]["planned"] == {"quantity": 96, "cost": 0.96}
    assert vm["costs"]["forgotten"] == {"quantity": 1460, "cost": 14.6}
    assert disk["costs"]["forgotten"]["quantity"] == pytest.approx(2.0)          # 2 disks x 1 month
    assert disk["costs"]["planned"]["quantity"] == pytest.approx(2 * 48 / 730)
    assert r["totals"]["forgotten"] == pytest.approx(14.6 + 4.0 + 0.02, abs=0.01)
    assert "planned total" in text and "forgotten total" in text


# ---------------- R15: fail-closed exit codes
def test_missing_ceiling_is_a_usage_error(tmp_path):
    p = tmp_path / "m.json"
    p.write_text(json.dumps(MODEL))
    assert pl.main([str(p)], fetcher=lambda f: GOOD[f], now=NOW) == 2


def test_planned_over_ceiling_exits_4(tmp_path):
    code, text, _ = run(tmp_path, args=("--ceiling", "0.5"))
    assert code == 4 and "CEILING EXCEEDED" in text


def test_forgotten_over_its_ceiling_exits_4(tmp_path):
    code, text, _ = run(tmp_path, args=("--ceiling", "10", "--forgotten-ceiling", "5"))
    assert code == 4 and "forgotten" in text


def test_any_unpriced_item_is_incomplete_even_if_under_ceiling(tmp_path):
    rows = {**GOOD, "blob": []}
    code, text, r = run(tmp_path, rows=rows)
    assert code == 3 and r["complete"] is False
    assert "INCOMPLETE" in text and "not a valid estimate" in text


def test_ambiguous_meters_are_incomplete(tmp_path):
    rows = {**GOOD, "vm": [row("vm-a", 0.01, "1 Hour"), row("vm-b", 0.02, "1 Hour")]}
    code, _, r = run(tmp_path, rows=rows)
    assert code == 3 and "2 matching meters" in r["items"][0]["problems"][0]


def test_api_failure_is_incomplete(tmp_path):
    def boom(f):
        raise pl.PricingError("Retail Prices API request failed: timeout")
    p = tmp_path / "m.json"
    p.write_text(json.dumps(MODEL))
    with redirect_stdout(io.StringIO()):
        assert pl.main([str(p), "--ceiling", "10"], fetcher=boom, now=NOW) == 3


# ---------------- R16: units and effective dates
def test_wrong_unit_is_rejected(tmp_path):
    rows = {**GOOD, "disk": [row("disk", 0.003, "1 Hour")]}      # model expects per-Month
    code, _, r = run(tmp_path, rows=rows)
    assert code == 3 and "is not per Month" in r["items"][1]["problems"][0]


def test_unknown_unit_is_rejected(tmp_path):
    rows = {**GOOD, "vm": [row("vm", 1, "1 Furlong")]}
    code, _, r = run(tmp_path, rows=rows)
    assert code == 3 and "unrecognised unit" in r["items"][0]["problems"][0]


def test_multiplied_units_are_normalised(tmp_path):
    rows = {**GOOD, "vm": [row("vm", 1.0, "100 Hours")]}          # = 0.01 per hour
    code, _, r = run(tmp_path, rows=rows)
    assert code == 0 and r["items"][0]["unitPrice"] == pytest.approx(0.01)


def test_future_only_price_is_rejected(tmp_path):
    rows = {**GOOD, "vm": [row("vm", 0.01, "1 Hour", start="2027-02-01T00:00:00Z")]}
    code, _, r = run(tmp_path, rows=rows)
    assert code == 3 and "future-dated" in " ".join(r["items"][0]["problems"])


def test_latest_effective_version_wins_and_future_version_ignored(tmp_path):
    rows = {**GOOD, "vm": [row("vm", 0.01, "1 Hour", start="2025-01-01T00:00:00Z"),
                           row("vm", 0.02, "1 Hour", start="2026-06-01T00:00:00Z"),
                           row("vm", 0.05, "1 Hour", start="2027-06-01T00:00:00Z")]}
    code, text, r = run(tmp_path, rows=rows)
    assert code == 0 and r["items"][0]["unitPrice"] == pytest.approx(0.02)
    assert "2026-06-01" in text                                     # effective date shown


def test_non_usd_reservation_and_higher_tiers_are_excluded(tmp_path):
    rows = {**GOOD, "vm": [row("vm", 0.01, "1 Hour"),
                           row("vm-eur", 0.009, "1 Hour", currencyCode="EUR"),
                           row("vm-ri", 50, "1 Hour", reservationTerm="1 Year"),
                           row("vm-t2", 0.005, "1 Hour", tierMinimumUnits=1000)]}
    code, _, r = run(tmp_path, rows=rows)
    assert code == 0 and r["items"][0]["meter"]["meterName"] == "vm"


@pytest.mark.parametrize("unit, expected", [("1 Hour", (1, "Hour")), ("1/Month", (1, "Month")),
                                            ("1 GB/Month", (1, "GB/Month")), ("10K", (10000, "Unit")),
                                            ("100 Hours", (100, "Hour")), ("1/Day", (1, "Day"))])
def test_parse_unit(unit, expected):
    assert pl.parse_unit(unit) == expected


def test_committed_cost_model_is_well_formed():
    model = json.loads((SCRIPTS / "cost-model.json").read_text())
    assert model["scenarios"]["planned"]["hours"] == 48
    assert model["scenarios"]["forgotten"]["hours"] == 730
    for item in model["items"]:
        assert item["expectedUnit"] in {"Hour", "Month", "GB/Month", "Day"}
        pl.quantity(item, 48)                                       # raises if the unit has no rule
