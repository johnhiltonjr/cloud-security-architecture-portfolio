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


@pytest.mark.parametrize(
    "role, changes, expected",
    [
        ("prod", {"addressPrefix": "10.240.0.0/24", "subnetPrefix": "10.240.0.64/26"}, "overlaps"),
        ("nonprod", {"subnetPrefix": "10.240.9.0/26"}, "outside VNet"),
        ("avd", {"subnetPrefix": "10.240.3.0/30"}, "smaller than"),
        ("hub", {"addressPrefix": "172.16.0.0/24", "subnetPrefix": "172.16.0.0/26"}, "outside proposed"),
        ("hub", {"addressPrefix": "10.240.0.1/24"}, "invalid prefix"),
        ("prod", {"vnetName": "vnet-hp-hub-scus-01"}, "Duplicate vnetName"),
    ],
)
def test_bad_plans_are_rejected(plan, role, changes, expected):
    errors = validate(_mutate(plan, role, **changes))
    assert any(expected in e for e in errors), errors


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
