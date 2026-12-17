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
        for unit in pl.expected_units(item):
            assert unit in {"Hour", "Month", "GB/Month", "Day", "GB"}
            for key, sc in model["scenarios"].items():
                pl.quantity(item, sc["hours"], unit, key)           # raises if the unit has no rule


# ---------------- G6: regionPreference, near misses, Defender applicability and coverage
def test_region_preference_picks_regional_over_zonal(tmp_path):
    model = {"scenarios": MODEL["scenarios"], "items": [{"name": "pe", "filter": "pe", "expectedUnit": "Hour",
             "regionPreference": [{"field": "armRegionName", "pattern": "^southcentralus$"},
                                  {"field": "location", "pattern": "^Zone 1$"}]}]}
    rows = {"pe": [row("pe-zone", 0.02, "1 Hour", armRegionName="", location="Zone 1"),
                   row("pe-scus", 0.01, "1 Hour")]}
    code, _, r = run(tmp_path, rows=rows, model=model)
    assert code == 0 and r["items"][0]["meter"]["meterName"] == "pe-scus"
    rows = {"pe": [row("pe-zone", 0.02, "1 Hour", armRegionName="", location="Zone 1")]}
    code, _, r = run(tmp_path, rows=rows, model=model)
    assert code == 0 and r["items"][0]["meter"]["meterName"] == "pe-zone"
    rows = {"pe": [row("a", 0.02, "1 Hour"), row("b", 0.03, "1 Hour")]}
    assert run(tmp_path, rows=rows, model=model)[0] == 3                 # same tier twice: ambiguous


def test_zero_matches_reports_near_misses_with_region(tmp_path):
    model = {"scenarios": MODEL["scenarios"], "items": [{"name": "x", "filter": "x", "expectedUnit": "Hour",
             "match": {"meterName": "^nothing$"}}]}
    code, text, r = run(tmp_path, rows={"x": [row("close", 0.01, "1 Hour", location="US South Central")]}, model=model)
    assert code == 3 and r["items"][0]["nearMisses"][0]["meterName"] == "close"
    assert "near misses" in text and "US South Central" in text


DEF_MODEL = {"scenarios": MODEL["scenarios"],
             "defenderCoverage": {"VirtualMachines": {"reason": "2 VMs"},
                                  "StorageAccounts": {"reason": "1 account", "billableExtensions": ["OnUploadMalwareScanning"]}},
             "items": [{"name": "servers", "filter": "d", "expectedUnit": "Hour", "count": 2,
                        "match": {"meterName": "^Standard P2( Node)?$"},
                        "requiresDefenderPlan": {"name": "VirtualMachines", "subPlan": "P2"}},
                       {"name": "storage", "filter": "s", "expectedUnit": ["Month", "Hour"],
                        "requiresDefenderPlan": {"name": "StorageAccounts", "subPlan": "DefenderForStorageV2"}},
                       {"name": "malware", "filter": "m", "expectedUnit": "GB", "usage": {"planned": 1, "forgotten": 1},
                        "requiresDefenderPlan": {"name": "StorageAccounts", "subPlan": "DefenderForStorageV2",
                                                 "extension": "OnUploadMalwareScanning"}}]}
DEF_ROWS = {"d": [row("Standard P2 Trial", 0.0, "1 Hour"), row("Standard P2 Node", 0.02, "1 Hour"),
                  row("Standard P2 Node - MDATP Benefit", 0.0137, "1 Hour")],
            "s": [row("Standard Storage Account", 10.0, "1/Month")],
            "m": [row("Malware Scanning", 0.15, "1 GB")]}


def defender_file(tmp_path, plans):
    f = tmp_path / "defender-pricing.json"
    f.write_text(json.dumps({"value": plans}))
    return str(f)


def test_defender_items_fail_closed_without_inventory(tmp_path):
    code, text, r = run(tmp_path, rows=DEF_ROWS, model=DEF_MODEL)
    assert code == 3 and "not verified" in text


def test_defender_free_plans_are_not_applicable(tmp_path):
    f = defender_file(tmp_path, [{"name": "VirtualMachines", "pricingTier": "Free"},
                                 {"name": "StorageAccounts", "pricingTier": "Free"}])
    code, text, r = run(tmp_path, rows=DEF_ROWS, model=DEF_MODEL, args=("--ceiling", "10", "--defender-pricing", f))
    assert code == 0 and r["totals"] == {"planned": 0, "forgotten": 0}
    assert all(i.get("notApplicable") for i in r["items"]) and "n/a" in text


def test_defender_p2_uses_paid_node_meter_not_trial_or_benefit(tmp_path):
    f = defender_file(tmp_path, [{"name": "VirtualMachines", "pricingTier": "Standard", "subPlan": "P2",
                                  "freeTrialRemainingTime": "P20D"},
                                 {"name": "StorageAccounts", "pricingTier": "Standard", "subPlan": "DefenderForStorageV2",
                                  "extensions": [{"name": "OnUploadMalwareScanning", "isEnabled": "True"}]}])
    code, _, r = run(tmp_path, rows=DEF_ROWS, model=DEF_MODEL, args=("--ceiling", "100", "--defender-pricing", f))
    assert code == 0
    servers, storage, malware = r["items"]
    assert servers["meter"]["meterName"] == "Standard P2 Node"
    assert servers["costs"]["forgotten"]["cost"] == pytest.approx(2 * 730 * 0.02)
    assert storage["costs"]["forgotten"]["cost"] == pytest.approx(10.0)
    assert malware["costs"]["planned"] == {"quantity": 1.0, "cost": 0.15}


def test_malware_item_not_applicable_when_extension_disabled(tmp_path):
    f = defender_file(tmp_path, [{"name": "VirtualMachines", "pricingTier": "Free"},
                                 {"name": "StorageAccounts", "pricingTier": "Standard", "subPlan": "DefenderForStorageV2",
                                  "extensions": [{"name": "OnUploadMalwareScanning", "isEnabled": "False"}]}])
    code, _, r = run(tmp_path, rows=DEF_ROWS, model=DEF_MODEL, args=("--ceiling", "100", "--defender-pricing", f))
    assert code == 0 and r["items"][2].get("notApplicable") and "meter" in r["items"][1]


@pytest.mark.parametrize("plans, expect", [
    ([{"name": "VirtualMachines", "pricingTier": "Standard", "subPlan": "P1"},
      {"name": "StorageAccounts", "pricingTier": "Free"}], "no cost item prices it"),           # unmodelled subPlan
    ([{"name": "VirtualMachines", "pricingTier": "Free"},
      {"name": "StorageAccounts", "pricingTier": "Standard", "subPlan": "PerTransaction"}], "no cost item prices it"),
    ([{"name": "VirtualMachines", "pricingTier": "Free"}], "missing from the inventory"),
    ([{"name": "VirtualMachines", "pricingTier": "Weird"},
      {"name": "StorageAccounts", "pricingTier": "Free"}], "unexpected pricingTier"),
])
def test_defender_coverage_gaps_are_incomplete(tmp_path, plans, expect):
    f = defender_file(tmp_path, plans)
    code, text, _ = run(tmp_path, rows=DEF_ROWS, model=DEF_MODEL, args=("--ceiling", "100", "--defender-pricing", f))
    assert code == 3 and expect in text


def test_unreadable_defender_inventory_is_incomplete(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    code, text, _ = run(tmp_path, rows=DEF_ROWS, model=DEF_MODEL, args=("--ceiling", "100", "--defender-pricing", str(bad)))
    assert code == 3 and "cannot read" in text


def test_usage_item_needs_a_quantity_for_every_scenario(tmp_path):
    model = {"scenarios": MODEL["scenarios"], "items": [{"name": "g", "filter": "g", "expectedUnit": "GB",
                                                         "usage": {"planned": 1}}]}
    assert run(tmp_path, rows={"g": [row("g", 0.1, "1 GB")]}, model=model)[0] == 3


# ---------------- G6: the committed model selects the intended meter from the candidates seen on Beehive.
# Row shapes mirror the 2026-12-17 Beehive report; prices and IDs are synthetic.
def committed_rows():
    model = json.loads((SCRIPTS / "cost-model.json").read_text())
    by = {i["name"]: i["filter"] for i in model["items"]}
    f = {k.split(" (")[0]: v for k, v in by.items()}
    rows = {}
    rows[f["Test VMs"]] = [row("B2ats v2", 0.02, "1 Hour", productName="Basv2 Series Cloud Services", meterId="cs"),
                           row("B2ats v2", 0.01, "1 Hour", productName="Virtual Machines Basv2 Series", meterId="vm"),
                           row("B2ats v2", 0.02, "1 Hour", productName="Virtual Machines Basv2 Series Windows", meterId="w"),
                           row("B2ats v2 Spot", 0.002, "1 Hour", productName="Virtual Machines Basv2 Series",
                               skuName="B2ats v2 Spot", meterId="spot")]
    rows[f["OS disks"]] = [row("E4 LRS Disk", 2.4, "1/Month")]
    rows[f["Defender for Servers Plan 2 on the 2 test VMs"]] = [
        row(n, p, "1 Hour", productName="Microsoft Defender for Servers") for n, p in
        (("Standard P2 Trial", 0), ("Standard P2 Node", 0.02), ("Standard P2 Node - MDATP Benefit", 0.0137))]
    rows[f["Blob private endpoint"]] = [
        row("Standard Private Endpoint", 0.01, "1 Hour", productName="Virtual Network Private Link",
            armRegionName="Global", location="Global", meterId="pe-global"),
        row("Standard Private Endpoint", 0.0125, "1 Hour", productName="Virtual Network Private Link",
            armRegionName="usgovtexas", location="US Gov TX", meterId="gov"),
        row("Standard Data Processed - Ingress", 0.01, "1 GB", productName="Virtual Network Private Link", meterId="in")]
    rows[f["Private DNS zone"]] = [
        row("Private Zone", 0.5, "1", productName="Azure DNS", skuName="Private", serviceName="Azure DNS",
            armRegionName="", location="Zone 1", meterId="z1"),
        row("Private Zone", 0.63, "1/Month", productName="Azure DNS", armRegionName="", location="US Gov Zone 1", meterId="g1"),
        row("Private Zones Over 25", 0.1, "1/Month", productName="Azure DNS", armRegionName="", location="Zone 1", meterId="o")]
    rows[f["Storage account, Hot LRS blob data"]] = [row("Hot LRS Data Stored", 0.0184, "1 GB/Month",
                                                         productName="General Block Blob v2")]
    rows[f["Defender for Storage on the test storage account"]] = rows[f["Defender for Servers Plan 2 on the 2 test VMs"]] + [
        row("Standard Storage Account", 10, "1/Month", productName="Microsoft Defender for Storage", meterId="sa"),
        row("Standard Storage Account Trial", 0, "1/Month", productName="Microsoft Defender for Storage", meterId="sat"),
        row("Malware Scanning", 0.15, "1 GB", productName="Microsoft Defender for Storage - Malware Scanning", meterId="mw")]
    return rows


def test_committed_model_selects_intended_meters(tmp_path):
    rows = committed_rows()
    model = json.loads((SCRIPTS / "cost-model.json").read_text())
    f = defender_file(tmp_path, [{"name": "VirtualMachines", "pricingTier": "Standard", "subPlan": "P2"},
                                 {"name": "StorageAccounts", "pricingTier": "Standard", "subPlan": "DefenderForStorageV2",
                                  "extensions": [{"name": "OnUploadMalwareScanning", "isEnabled": "True"}]},
                                 {"name": "CloudPosture", "pricingTier": "Free"}])
    code, text, r = run(tmp_path, rows=rows, model=model, args=("--ceiling", "100", "--defender-pricing", f))
    assert code == 0, text
    got = {i["name"].split(" (")[0]: i.get("meter", {}) for i in r["items"]}
    assert got["Test VMs"]["productName"] == "Virtual Machines Basv2 Series"
    assert got["Defender for Servers Plan 2 on the 2 test VMs"]["meterName"] == "Standard P2 Node"
    assert got["Blob private endpoint"]["armRegionName"] == "Global"        # as seen on Beehive: no regional meter
    assert got["Private DNS zone"]["location"] == "Zone 1" and got["Private DNS zone"]["retailPrice"] == 0.5
    assert got["Defender for Storage on the test storage account"]["meterName"] == "Standard Storage Account"
    assert got["Defender for Storage malware scanning on upload"]["meterName"] == "Malware Scanning"


def test_committed_model_blocks_when_cspm_is_on_and_unpriced(tmp_path):
    model = json.loads((SCRIPTS / "cost-model.json").read_text())
    f = defender_file(tmp_path, [{"name": "VirtualMachines", "pricingTier": "Free"},
                                 {"name": "StorageAccounts", "pricingTier": "Free"},
                                 {"name": "CloudPosture", "pricingTier": "Standard"}])
    code, text, _ = run(tmp_path, rows=committed_rows(), model=model, args=("--ceiling", "100", "--defender-pricing", f))
    assert code == 3 and "CloudPosture is Standard" in text


# ---------------- G6 follow-up: Azure DNS publishes unitOfMeasure '1' (seen on Beehive 2026-12-17)
DNS_METER = {"serviceName": "Azure DNS", "productName": "Azure DNS", "skuName": "Private",
             "meterName": "Private Zone", "location": "Zone 1", "type": "Consumption"}
UI_MODEL = {"scenarios": MODEL["scenarios"], "items": [{"name": "dns", "filter": "d", "expectedUnit": "Month",
            "unitInterpretation": {"apiUnit": "1", "means": "Month", "meter": DNS_METER, "source": "pricing page"}}]}


def dns_row(unit="1", **over):
    kw = {k: v for k, v in DNS_METER.items() if k not in ("meterName", "type")}
    kw.update(armRegionName="")
    kw.update(over)
    return row(over.pop("meterName", "Private Zone"), 0.5, unit, **kw)


def test_verified_dns_meter_with_unit_1_is_priced_per_month(tmp_path):
    code, text, r = run(tmp_path, rows={"d": [dns_row()]}, model=UI_MODEL)
    assert code == 0 and r["items"][0]["costs"]["forgotten"]["cost"] == 0.5
    assert r["items"][0]["costs"]["planned"]["quantity"] == pytest.approx(48 / 730)
    assert "read as per Month" in text


@pytest.mark.parametrize("over", [{"meterName": "Private Zones"}, {"skuName": "Public"}, {"location": "US Gov Zone 1"},
                                  {"productName": "Azure DNS Private Resolver"}, {"serviceName": "Other"}])
def test_unit_1_on_any_other_meter_is_rejected(tmp_path, over):
    code, text, _ = run(tmp_path, rows={"d": [dns_row(**over)]}, model=UI_MODEL)
    assert code == 3 and "is not per Month" in text


@pytest.mark.parametrize("unit", ["10", "1 Hour", "1 Count", " 1/Day"])
def test_other_units_on_the_verified_meter_are_still_validated(tmp_path, unit):
    assert run(tmp_path, rows={"d": [dns_row(unit)]}, model=UI_MODEL)[0] == 3


def test_unit_1_without_an_interpretation_is_rejected(tmp_path):
    model = {"scenarios": MODEL["scenarios"], "items": [{"name": "x", "filter": "d", "expectedUnit": "Month"}]}
    code, text, _ = run(tmp_path, rows={"d": [dns_row()]}, model=model)
    assert code == 3 and "is not per Month" in text


def test_interpretation_without_meter_binding_never_applies(tmp_path):
    model = json.loads(json.dumps(UI_MODEL))
    del model["items"][0]["unitInterpretation"]["meter"]
    assert run(tmp_path, rows={"d": [dns_row()]}, model=model)[0] == 3
