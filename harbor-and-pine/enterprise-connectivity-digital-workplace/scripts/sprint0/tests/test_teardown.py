"""Tests for teardown-ecdw.sh (R09 external dependencies, R14 fail-closed). Stub az only: nothing is deleted."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "teardown-ecdw.sh"
SUB = "11111111-2222-3333-4444-555555555555"
TENANT = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
RG = "rg-hp-ecdw-scus-01"
EXTRA = "22222222-3333-4444-5555-666666666666"


@pytest.fixture
def env(tmp_path):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    az = bindir / "az"
    az.write_text(f"#!/bin/sh\nexec {sys.executable} {HERE / 'stub_az.py'} \"$@\"\n")
    az.chmod(0o755)
    home = tmp_path / "home"
    home.mkdir(mode=0o700)
    e = {**os.environ, "PATH": f"{bindir}{os.pathsep}{os.environ['PATH']}", "STUB_LOG": str(tmp_path / "calls.jsonl"),
         "STUB_BODY_LOG": str(tmp_path / "bodies.jsonl"), "STUB_SUB": SUB, "STUB_TENANT": TENANT,
         "STUB_NAME": "sub-sandbox", "STUB_SCENARIO": ""}
    return e, home, tmp_path


def run(env, *extra, scenario="", rg=RG, out_name="td"):
    e, home, _ = env
    e = {**e, "STUB_SCENARIO": scenario}
    return subprocess.run(["bash", str(SCRIPT), "--subscription-id", SUB, "--tenant-id", TENANT,
                           "--expected-name", "sub-sandbox", "--resource-group", rg, "--out", str(home / out_name), *extra],
                          env=e, capture_output=True, text=True)


def calls(env):
    p = env[2] / "calls.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def deleted(env):
    return [a for a in calls(env) if a[:2] == ["group", "delete"]]


def test_dry_run_with_clean_environment_is_ready_and_deletes_nothing(env):
    r = run(env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "READY (dry run)" in r.stdout
    assert not deleted(env)
    assert not any(a[:2] == ["account", "set"] for a in calls(env))


@pytest.mark.parametrize("scenario, check", [
    ("rg_missing", "rg-ownership"), ("rg_tags_wrong", "rg-ownership"),
    ("lock", "locks"), ("sub_lock", "locks"),
    ("foreign", "foreign-resources"), ("dep_peering", "inbound-peerings"),
    ("dep_dnslink", "external-dns-links"), ("dep_zonelink", "ecdw-zone-links-out"),
    ("dep_pe", "external-private-endpoints"), ("dep_nic", "external-nics"), ("dep_flowlog", "flow-logs"),
    ("td_graph_fail", "inbound-peerings"),
])
def test_each_safeguard_blocks_even_with_execute(env, scenario, check):
    r = run(env, "--execute", "--confirm-resource-group", RG, scenario=scenario)
    assert r.returncode == 4, r.stdout + r.stderr
    assert "BLOCKED" in r.stdout and any(l.startswith("blocked") and check in l for l in r.stdout.splitlines())
    assert not deleted(env)


def test_lock_on_an_unrelated_group_does_not_block(env):
    assert run(env, scenario="other_lock").returncode == 0


def test_query_failure_is_fail_closed(env):
    r = run(env, scenario="td_graph_fail")
    assert r.returncode == 4 and "cannot prove" in r.stdout


@pytest.mark.parametrize("extra", [("--execute",), ("--execute", "--confirm-resource-group", "rg-hp-ecdw-scus-02")])
def test_execute_requires_exact_confirmation(env, extra):
    r = run(env, *extra)
    assert r.returncode == 2 and "confirm-resource-group" in r.stderr
    assert calls(env) == []                       # refused before any Azure call


@pytest.mark.parametrize("rg", ["rg-hp-jit-lab-scus-01", "NetworkWatcherRG", "rg-hp-ecdw-scus-01; rm -rf /"])
def test_non_ecdw_groups_are_refused(env, rg):
    r = run(env, rg=rg)
    assert r.returncode == 2 and "naming pattern" in r.stderr
    assert calls(env) == []


def test_confirmed_execute_deletes_once_and_verifies(env):
    r = run(env, "--execute", "--confirm-resource-group", RG)
    assert r.returncode == 0, r.stdout + r.stderr
    d = deleted(env)
    assert len(d) == 1 and "--subscription" in d[0] and SUB in d[0] and RG in d[0]
    assert "VERIFIED" in r.stdout


def test_unverified_delete_returns_1(env):
    r = run(env, "--execute", "--confirm-resource-group", RG, scenario="delete_fail")
    assert r.returncode == 1 and "NOT VERIFIED" in r.stdout


def _bodies(env):
    return [json.loads(l) for l in (env[2] / "bodies.jsonl").read_text().splitlines()]


# ---------------- R09: dependency discovery restricted to explicitly authorized subscriptions
def test_dependency_checks_default_to_the_verified_subscription_only(env):
    assert run(env).returncode == 0
    bodies = _bodies(env)
    dep = [b for b in bodies if "not(tolower" in b["query"] or "flowlogs" in b["query"]]
    assert len(dep) == 6
    assert all(b.get("subscriptions") == [SUB] for b in bodies), "a query was not scoped to explicit subscription IDs"


def test_authorized_extra_subscription_is_included_after_tenant_check(env):
    r = run(env, "--authorized-subscription-ids", f" {EXTRA} , {SUB}")
    assert r.returncode == 0, r.stdout + r.stderr
    dep = [b for b in _bodies(env) if "not(tolower" in b["query"] or "flowlogs" in b["query"]]
    assert dep and all(b["subscriptions"] == [SUB, EXTRA] for b in dep)
    shows = [a for a in calls(env) if a[:2] == ["account", "show"]]
    assert any(EXTRA in a for a in shows)


def test_subscription_in_another_tenant_is_refused(env):
    e, home, _ = env
    e["STUB_FOREIGN_SUBS"] = EXTRA
    r = run(env, "--authorized-subscription-ids", EXTRA)
    assert r.returncode == 2 and "different tenant" in r.stderr
    assert not (home / "td").exists() and not deleted(env)


def test_unreadable_authorized_subscription_is_refused(env):
    e, home, _ = env
    e["STUB_UNREADABLE_SUBS"] = EXTRA
    r = run(env, "--authorized-subscription-ids", EXTRA)
    assert r.returncode == 2 and "not readable" in r.stderr and not (home / "td").exists()


def test_malformed_authorized_subscription_id_is_refused(env):
    r = run(env, "--authorized-subscription-ids", "not-a-guid")
    assert r.returncode == 2 and "non-GUID" in r.stderr and calls(env) == []


def test_graph_helper_has_no_tenant_wide_mode(tmp_path):
    sys.path.insert(0, str(SCRIPT.parent))
    import inventory_support as inv
    assert inv.graph_query(None, "resources", tmp_path)["complete"] is False
    assert inv.graph_query([], "resources", tmp_path)["exit_code"] == 2
    r = subprocess.run([sys.executable, str(SCRIPT.parent / "inventory_support.py"), "graph", "--subscription-id", SUB,
                        "--all-subscriptions", "--name", "x", "--query", "q", "--out-dir", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode != 0 and "unrecognized arguments: --all-subscriptions" in r.stderr


# ---------------- R14: ownership tag parser fails closed
@pytest.mark.parametrize("scenario, reason", [
    ("rg_malformed_json", "malformed"),
    ("rg_empty", "malformed"),
    ("rg_not_object", "not an object"),
    ("rg_name_mismatch", "name does not match"),
    ("rg_tags_null", "tags missing or not an object"),
    ("rg_tags_not_object", "tags missing or not an object"),
    ("rg_tags_wrong", "ownership tags wrong"),
])
def test_ownership_parser_rejects_bad_data(env, scenario, reason):
    r = run(env, "--execute", "--confirm-resource-group", RG, scenario=scenario)
    assert r.returncode == 4, r.stdout + r.stderr
    line = next(l for l in r.stdout.splitlines() if "rg-ownership" in l)
    assert line.startswith("blocked") and reason in line
    assert not deleted(env)


def test_ownership_parser_nonzero_exit_blocks_even_if_it_prints_ok(env, tmp_path):
    """Simulate a parser that crashes after printing OK: exit status must be honoured."""
    e, _, _ = env
    shim = tmp_path / "shim"
    shim.mkdir()
    real = sys.executable
    (shim / "python3").write_text(
        "#!/bin/sh" + chr(10)
        + 'case "$*" in *"ownership tags wrong"*) echo OK; exit 1 ;; esac' + chr(10)
        + f'exec {real} "$@"' + chr(10))
    (shim / "python3").chmod(0o755)
    e["PATH"] = f"{shim}{os.pathsep}{e['PATH']}"
    r = run(env, "--execute", "--confirm-resource-group", RG)
    assert r.returncode == 4
    line = next(l for l in r.stdout.splitlines() if "rg-ownership" in l)
    assert line.startswith("blocked") and "parser exit 1" in line
    assert not deleted(env)


def test_identity_mismatch_refused_before_output(env):
    e, home, _ = env
    e2 = {**e, "STUB_TENANT": "aaaaaaaa-bbbb-cccc-dddd-ffffffffffff"}
    r = subprocess.run(["bash", str(SCRIPT), "--subscription-id", SUB, "--tenant-id", TENANT, "--expected-name",
                        "sub-sandbox", "--resource-group", RG, "--out", str(home / "x")], env=e2, capture_output=True, text=True)
    assert r.returncode == 2 and not (home / "x").exists()
