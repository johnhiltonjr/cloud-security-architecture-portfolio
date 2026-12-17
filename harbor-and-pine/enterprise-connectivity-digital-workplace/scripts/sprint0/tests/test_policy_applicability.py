"""Tests for policy_applicability.py (R11). Synthetic policy data only."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import policy_applicability as pa  # noqa: E402

SUB = "11111111-2222-3333-4444-555555555555"
RG = "rg-hp-ecdw-scus-01"
NOW = datetime(2026, 12, 17, tzinfo=timezone.utc)
PLANNED = {"microsoft.storage/storageaccounts", "microsoft.network/virtualnetworks"}
MG = "/providers/Microsoft.Management/managementGroups"
BI = "/providers/Microsoft.Authorization/policyDefinitions"

STORAGE_RULE = {"if": {"allOf": [{"field": "type", "equals": "Microsoft.Storage/storageAccounts"},
                                 {"field": "Microsoft.Storage/storageAccounts/publicNetworkAccess", "notEquals": "Disabled"}]},
                "then": {"effect": "[parameters('effect')]"}}
LOCATION_RULE = {"if": {"not": {"field": "location", "in": "[parameters('listOfAllowedLocations')]"}},
                 "then": {"effect": "deny"}}
KV_RULE = {"if": {"field": "type", "equals": "Microsoft.KeyVault/vaults"}, "then": {"effect": "[parameters('effect')]"}}


def definition(pid, rule, default_effect=None, name="def"):
    params = {"effect": {"defaultValue": default_effect}} if default_effect else {}
    return {"id": pid, "properties": {"displayName": name, "policyRule": rule, "parameters": params}}


def assignment(name, scope, pid, **props):
    p = {"displayName": name, "scope": scope, "policyDefinitionId": pid, "enforcementMode": "Default", "notScopes": []}
    p.update(props)
    return {"id": f"{scope}/providers/Microsoft.Authorization/policyAssignments/{name}", "name": name, **p}


@pytest.fixture
def raw(tmp_path):
    def build(assignments, definitions, exemptions=(), chain=("mg-lab", "tenant-root"), statuses=None):
        d = tmp_path / "raw"
        d.mkdir(exist_ok=True)
        (d / "account.json").write_text(json.dumps({"id": SUB}))
        (d / "mg-ancestry.json").write_text(json.dumps({"data": [{"mgChain": [{"name": n} for n in chain]}]}))
        (d / "policy-assignments.json").write_text(json.dumps(list(assignments)))
        (d / "policy-exemptions.json").write_text(json.dumps(list(exemptions)))
        (d / "policy-definitions.json").write_text(json.dumps(
            {"definitions": {k.lower(): v for k, v in definitions.items()}, "failed": [], "complete": True}))
        st = statuses or {}
        (d / "collection-report.json").write_text(json.dumps(
            [{"name": n, "status": st.get(n, "ok")} for n in
             ("mg-ancestry", "policy-assignments", "policy-exemptions", "policy-definitions")]))
        return d
    return build


def classes(result):
    return {(r["assignment"], r["member"]): r["class"] for r in result["rows"]}


def test_scope_effect_and_enforcement_classification(raw):
    s_id, l_id, k_id = f"{BI}/storage-pna", f"{BI}/allowed-locations", f"{BI}/kv-pna"
    defs = {s_id: definition(s_id, STORAGE_RULE, "Audit", "Storage PNA"),
            l_id: definition(l_id, LOCATION_RULE, name="Allowed locations"),
            k_id: definition(k_id, KV_RULE, "Deny", "KV PNA")}
    d = raw([
        assignment("storage-deny-mg", f"{MG}/mg-lab", s_id, parameters={"effect": {"value": "Deny"}}),
        assignment("storage-audit-sub", f"/subscriptions/{SUB}", s_id),
        assignment("locations-dne", f"/subscriptions/{SUB}", l_id, enforcementMode="DoNotEnforce"),
        assignment("other-rg", f"/subscriptions/{SUB}/resourceGroups/rg-hp-jit-lab-scus-01", l_id),
        assignment("other-mg", f"{MG}/mg-elsewhere", l_id),
        assignment("excluded", f"/subscriptions/{SUB}", l_id, notScopes=[f"/subscriptions/{SUB}/resourceGroups/{RG}"]),
        assignment("kv", f"/subscriptions/{SUB}", k_id),
        assignment("rg-level-disabled", f"/subscriptions/{SUB}/resourceGroups/{RG}", s_id,
                   parameters={"effect": {"value": "Disabled"}}),
    ], defs)
    r = pa.analyse(d, RG, PLANNED, NOW)
    c = classes(r)
    assert c[("storage-deny-mg", "Storage PNA")] == "ENFORCING"
    assert c[("storage-audit-sub", "Storage PNA")] == "AUDIT"
    assert c[("locations-dne", "Allowed locations")] == "NOT_ENFORCED"
    assert c[("other-rg", "—")] == "OUT_OF_SCOPE"
    assert c[("other-mg", "—")] == "OUT_OF_SCOPE"
    assert c[("excluded", "—")] == "EXCLUDED"
    assert c[("rg-level-disabled", "Storage PNA")] == "DISABLED"
    kv = next(x for x in r["rows"] if x["assignment"] == "kv")
    assert kv["class"] == "ENFORCING" and kv["types"] == "no planned type matched (heuristic)"
    st = next(x for x in r["rows"] if x["assignment"] == "storage-deny-mg")
    assert st["types"] == "targets planned: microsoft.storage/storageaccounts"
    assert r["complete"] is True


def test_initiative_member_effect_resolves_through_set_parameters(raw):
    set_id = f"{MG}/mg-lab/providers/Microsoft.Authorization/policySetDefinitions/hp-baseline"
    s_id = f"{BI}/storage-pna"
    defs = {s_id: definition(s_id, STORAGE_RULE, "Audit", "Storage PNA"),
            set_id: {"id": set_id, "properties": {
                "displayName": "H&P baseline",
                "parameters": {"storageEffect": {"defaultValue": "Audit"}},
                "policyDefinitions": [{"policyDefinitionId": s_id, "policyDefinitionReferenceId": "c02",
                                       "parameters": {"effect": {"value": "[parameters('storageEffect')]"}}}]}}}
    d = raw([assignment("baseline", f"{MG}/mg-lab", set_id, parameters={"storageEffect": {"value": "Deny"}}),
             assignment("baseline-default", f"/subscriptions/{SUB}", set_id)], defs)
    c = classes(pa.analyse(d, RG, PLANNED, NOW))
    assert c[("baseline", "Storage PNA")] == "ENFORCING"
    assert c[("baseline-default", "Storage PNA")] == "AUDIT"


def test_exemptions_active_expired_and_member_specific(raw):
    s_id = f"{BI}/storage-pna"
    defs = {s_id: definition(s_id, STORAGE_RULE, "Deny", "Storage PNA")}
    a = assignment("storage", f"/subscriptions/{SUB}", s_id)
    a2 = assignment("storage-2", f"/subscriptions/{SUB}", s_id)
    a3 = assignment("storage-3", f"/subscriptions/{SUB}", s_id)
    ex = [
        {"id": f"/subscriptions/{SUB}/providers/Microsoft.Authorization/policyExemptions/e1",
         "properties": {"policyAssignmentId": a["id"], "exemptionCategory": "Waiver", "expiresOn": "2027-01-31T00:00:00Z"}},
        {"id": f"/subscriptions/{SUB}/providers/Microsoft.Authorization/policyExemptions/e2",
         "properties": {"policyAssignmentId": a2["id"], "exemptionCategory": "Waiver", "expiresOn": "2026-12-01T00:00:00Z"}},
        {"id": f"/subscriptions/{SUB}/resourceGroups/{RG}/providers/Microsoft.Storage/storageAccounts/sa1/providers/Microsoft.Authorization/policyExemptions/e3",
         "properties": {"policyAssignmentId": a3["id"], "exemptionCategory": "Mitigated"}},
    ]
    c = classes(pa.analyse(raw([a, a2, a3], defs, ex), RG, PLANNED, NOW))
    assert c[("storage", "Storage PNA")] == "EXEMPT"
    assert c[("storage-2", "Storage PNA")] == "ENFORCING"         # expired exemption ignored
    assert c[("storage-3", "Storage PNA")] == "NEEDS_REVIEW"      # resource-level exemption inside the RG


@pytest.mark.parametrize("case", ["missing_definition", "unknown_ancestry", "selectors", "incomplete_input", "unresolvable"])
def test_fail_closed_cases(raw, case, tmp_path, capsys):
    s_id = f"{BI}/storage-pna"
    defs = {s_id: definition(s_id, STORAGE_RULE, "Deny", "Storage PNA")}
    kwargs = {}
    a = assignment("x", f"{MG}/mg-lab", s_id)
    if case == "missing_definition":
        defs = {}
    elif case == "unknown_ancestry":
        kwargs["chain"] = ()
    elif case == "selectors":
        a["resourceSelectors"] = [{"name": "only-eastus"}]
    elif case == "incomplete_input":
        kwargs["statuses"] = {"policy-exemptions": "failed"}
    elif case == "unresolvable":
        defs = {s_id: definition(s_id, {"if": {}, "then": {"effect": "[concat('De','ny')]"}}, name="Storage PNA")}
    d = raw([a], defs, **kwargs)
    r = pa.analyse(d, RG, PLANNED, NOW)
    assert r["complete"] is False
    planned_file = tmp_path / "types.txt"
    planned_file.write_text("\n".join(PLANNED))
    assert pa.main([str(d), "--resource-group", RG, "--planned-types", str(planned_file)]) == 3
    assert "NEEDS REVIEW" in capsys.readouterr().out


def test_rendered_output_masks_subscription_id(raw):
    s_id = f"{BI}/storage-pna"
    d = raw([assignment("storage", f"/subscriptions/{SUB}", s_id)], {s_id: definition(s_id, STORAGE_RULE, "Deny", "S")})
    text = pa.render(pa.analyse(d, RG, PLANNED, NOW))
    assert SUB not in text and "applicability, not enforcement" in text
