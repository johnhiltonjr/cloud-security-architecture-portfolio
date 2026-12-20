"""Positive and negative tests for the offline network-plan rules."""
import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from network_plan import load_plan, overlaps_existing, validate  # noqa: E402


@pytest.fixture
def plan():
    return load_plan()


def test_committed_plan_passes(plan):
    assert validate(plan) == []


# Real sandbox prefixes are private and never committed. Point this at the PRIVATE sanitizer output:
#   ECDW_EXISTING_PREFIXES=~/ecdw-private/sanitized-<stamp>/existing-prefixes.txt pytest -q tests
import os  # noqa: E402

EXISTING = Path(os.environ.get("ECDW_EXISTING_PREFIXES", "/nonexistent/ecdw-existing-prefixes.txt")).expanduser()


@pytest.mark.skipif(not EXISTING.exists(), reason="set ECDW_EXISTING_PREFIXES to the private prefix file to run")
def test_committed_plan_avoids_recorded_sandbox_ranges(plan):
    prefixes = [l.strip() for l in EXISTING.read_text().splitlines() if l.strip() and not l.startswith("#")]
    assert overlaps_existing(plan, prefixes) == []


def _mutate(plan, role, **changes):
    bad = copy.deepcopy(plan)
    net = next(n for n in bad["networks"] if n["role"] == role)
    net.update(changes)
    return bad


def _mutate_subnet(plan, role, name, **changes):
    bad = copy.deepcopy(plan)
    net = next(n for n in bad["networks"] if n["role"] == role)
    sub = next(s for s in net["subnets"] + net.get("reserved", []) if s["name"] == name)
    for k, v in changes.items():
        if v is None:
            sub.pop(k, None)
        else:
            sub[k] = v
    return bad


@pytest.mark.parametrize(
    "role, changes, expected",
    [
        ("prod", {"addressPrefix": "10.240.0.0/24"}, "overlaps"),
        ("hub", {"addressPrefix": "172.16.0.0/24"}, "outside proposed"),
        ("hub", {"addressPrefix": "10.240.0.1/24"}, "invalid prefix"),
        ("prod", {"vnetName": "vnet-hp-hub-scus-01"}, "Duplicate vnetName"),
        ("nonprod", {"subnets": []}, "no subnets"),
    ],
)
def test_bad_plans_are_rejected(plan, role, changes, expected):
    errors = validate(_mutate(plan, role, **changes))
    assert any(expected in e for e in errors), errors


@pytest.mark.parametrize(
    "role, name, changes, expected",
    [
        ("nonprod", "snet-test", {"prefix": "10.240.9.0/26"}, "outside VNet"),
        ("avd", "snet-avd-candidate", {"prefix": "10.240.3.0/30"}, "smaller than"),
        ("prod", "snet-pe", {"prefix": "10.240.1.0/27"}, "overlaps snet-app"),
        ("prod", "snet-pe", {"prefix": "10.240.1.64/28"}, "must be /27 or larger"),
        ("prod", "snet-pe", {"privateEndpointNetworkPolicies": None}, "so NSG rules apply"),
        ("prod", "snet-pe", {"privateEndpointNetworkPolicies": "Disabled"}, "so NSG rules apply"),
        ("prod", "snet-app", {"privateEndpointNetworkPolicies": "Enabled"}, "non-PE subnet"),
        ("hub", "reserved-nva", {"prefix": "10.240.0.0/27"}, "overlaps snet-hub-test"),
        ("hub", "reserved-dns-resolver", {"prefix": "10.240.5.0/27"}, "outside VNet"),
    ],
)
def test_bad_subnets_are_rejected(plan, role, name, changes, expected):
    errors = validate(_mutate_subnet(plan, role, name, **changes))
    assert any(expected in e for e in errors), errors


def test_duplicate_subnet_name_rejected(plan):
    bad = copy.deepcopy(plan)
    prod = next(n for n in bad["networks"] if n["role"] == "prod")
    prod["subnets"][1]["name"] = prod["subnets"][0]["name"]
    assert any("duplicate subnet name" in e for e in validate(bad))


def test_private_endpoint_subnet_must_be_in_prod_only(plan):
    bad = copy.deepcopy(plan)
    prod = next(n for n in bad["networks"] if n["role"] == "prod")
    nonprod = next(n for n in bad["networks"] if n["role"] == "nonprod")
    nonprod["subnets"].append({"name": "snet-pe", "prefix": "10.240.2.64/27", "purpose": "private-endpoints",
                               "privateEndpointNetworkPolicies": "NetworkSecurityGroupEnabled"})
    assert any("exactly one private endpoint subnet" in e for e in validate(bad))
    prod["subnets"] = [s for s in prod["subnets"] if s["purpose"] != "private-endpoints"]
    assert any("in prod (D-06)" in e for e in validate(bad))


def test_wrong_region_rejected(plan):
    bad = copy.deepcopy(plan)
    bad["region"] = "eastus"
    assert any("region" in e for e in validate(bad))


def test_missing_network_rejected(plan):
    bad = copy.deepcopy(plan)
    bad["networks"] = [n for n in bad["networks"] if n["role"] != "avd"]
    errors = validate(bad)
    assert any("exactly four" in e for e in errors)
    assert any("roles" in e for e in errors)


def test_overlap_with_existing_detected(plan):
    assert overlaps_existing(plan, ["10.240.2.128/25"]) == [
        "nonprod: 10.240.2.0/24 overlaps existing 10.240.2.128/25"
    ]


def test_live_prefix_file_is_read_from_environment_not_repo():
    # The repo must never be the source of real ranges.
    assert "evidence" not in str(EXISTING)
