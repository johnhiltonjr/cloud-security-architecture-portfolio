"""A2: the traffic matrix (docs/sprint-1/traffic-matrix.md) expressed as plan data and NSG rules.

Proves: prod carries exactly ECDW-NSG-01/02 as approved; no other NSG has allow rules; the plan
validator rejects broad or untraceable rules; NSGs combine allow rules with the quarantine baseline
inline (no child-rule drift).
Does NOT prove: that traffic flows (IP flow verify and NTC tests after deployment).
"""
import copy
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from network_plan import validate

INFRA = Path(__file__).resolve().parents[1]
PLAN = json.loads((INFRA / "network-plan.json").read_text())

# The approved traffic matrix, row by row.
MATRIX = [
    {"id": "ECDW-NSG-01", "direction": "Outbound", "priority": 4000, "source": "10.240.1.0/26",
     "destination": "10.240.1.64/27", "protocol": "Tcp", "port": "443"},
    {"id": "ECDW-NSG-02", "direction": "Inbound", "priority": 4001, "source": "10.240.1.0/26",
     "destination": "10.240.1.64/27", "protocol": "Tcp", "port": "443"},
]


def network(plan, role):
    return next(n for n in plan["networks"] if n["role"] == role)


def test_prod_rules_match_the_approved_matrix():
    rules = network(PLAN, "prod").get("securityRules", [])
    got = [{k: r.get(k) for k in MATRIX[0]} for r in rules]
    assert got == MATRIX, "prod securityRules must match docs/sprint-1/traffic-matrix.md exactly"


def test_every_rule_cites_a_decision():
    for r in network(PLAN, "prod").get("securityRules", []):
        assert "D-06" in r["justification"]


@pytest.mark.parametrize("role", ["hub", "nonprod", "avd"])
def test_other_networks_have_no_allow_rules(role):
    assert not network(PLAN, role).get("securityRules")


def test_current_plan_is_valid():
    assert validate(PLAN) == []


def _with_rule(**changes):
    bad = copy.deepcopy(PLAN)
    rule = {"id": "ECDW-NSG-99", "name": "test", "direction": "Outbound", "priority": 3000,
            "source": "10.240.1.0/26", "destination": "10.240.1.64/27", "protocol": "Tcp",
            "port": "443", "justification": "D-06"}
    rule.update(changes)
    network(bad, "prod").setdefault("securityRules", []).append(rule)
    return bad


@pytest.mark.parametrize("changes, expected", [
    ({"priority": 4090}, "priority must be"),
    ({"protocol": "*"}, "protocol must be"),
    ({"port": "*"}, "single explicit port"),
    ({"port": "1-65535"}, "single explicit port"),
    ({"destination": "Storage"}, "no '*' or service tags"),
    ({"source": "*"}, "no '*' or service tags"),
    ({"destination": "10.240.2.0/26"}, "outside VNet"),
    ({"justification": "because"}, "cite a decision ID"),
    ({"priority": 4000}, "duplicate Outbound priority"),
    ({"id": "ECDW-NSG-01"}, "Duplicate security rule id"),
    ({"name": ""}, "rule missing"),
])
def test_validator_rejects_broad_or_untraceable_rules(changes, expected):
    errors = validate(_with_rule(**changes))
    assert any(expected in e for e in errors), errors


@pytest.fixture(scope="module")
def template(tmp_path_factory):
    env_path = os.environ.get("ECDW_COMPILED_TEMPLATE")
    if env_path:
        path = Path(env_path)
        assert path.is_file(), f"ECDW_COMPILED_TEMPLATE is set but {path} does not exist"
        return json.loads(path.read_text())
    bicep = os.environ.get("BICEP") or shutil.which("bicep")
    if not bicep:
        pytest.skip("no compiled template and no Bicep CLI")
    out = tmp_path_factory.mktemp("bicep") / "main.json"
    subprocess.run([bicep, "build", str(INFRA / "main.bicep"), "--outfile", str(out)], check=True)
    return json.loads(out.read_text())


def test_nsg_rules_are_inline_allow_plus_quarantine(template):
    nets = [r for r in template["resources"] if r.get("name", "").startswith("[format('hp-ecdw-{0}'")]
    assert len(nets) == 1
    inner = nets[0]["properties"]["template"]
    nsg = next(r for r in inner["resources"] if r["type"] == "Microsoft.Network/networkSecurityGroups")
    assert nsg["properties"]["securityRules"] == "[concat(variables('allowRules'), variables('quarantineRules'))]"
    denies = {r["name"]: r["properties"] for r in inner["variables"]["quarantineRules"]}
    assert denies["deny-all-inbound"]["priority"] == 4090 and denies["deny-all-inbound"]["access"] == "Deny"
    assert denies["deny-all-outbound"]["priority"] == 4091 and denies["deny-all-outbound"]["access"] == "Deny"
    assert not any(r["type"].endswith("/securityRules") for r in inner["resources"]), "no child rule resources"
