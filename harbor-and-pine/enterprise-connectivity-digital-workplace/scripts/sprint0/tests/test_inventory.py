"""Tests for the read-only sandbox inventory (R03–R06). Uses a stub `az`; never contacts Azure."""
from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
sys.path.insert(0, str(SCRIPTS))
import inventory_support as inv  # noqa: E402

SUB = "11111111-2222-3333-4444-555555555555"
TENANT = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
NAME = "sub-sandbox"
COLLECTIONS = {"account", "cli-version", "mg-ancestry", "resource-groups", "resources", "locks", "vnets",
               "network-watchers", "private-dns", "policy-assignments", "policy-exemptions",
               "defender-pricing", "my-role-assignments", "budgets", "policy-definitions"}


@pytest.fixture
def home(tmp_path):
    """A private, non-git 'home' folder (0700) to hold output directories."""
    h = tmp_path / "home"
    h.mkdir(mode=0o700)
    return h


@pytest.fixture
def stub(tmp_path):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    az = bindir / "az"
    az.write_text(f"#!/bin/sh\nexec {sys.executable} {HERE / 'stub_az.py'} \"$@\"\n")
    az.chmod(0o755)
    log = tmp_path / "az-calls.jsonl"
    env = {**os.environ, "PATH": f"{bindir}{os.pathsep}{os.environ['PATH']}", "STUB_LOG": str(log),
           "STUB_SUB": SUB, "STUB_TENANT": TENANT, "STUB_NAME": NAME, "STUB_SCENARIO": ""}
    return env, log


def run_inventory(env, out, sub=SUB, tenant=TENANT, name=NAME, scenario=""):
    env = {**env, "STUB_SCENARIO": scenario}
    return subprocess.run(["bash", str(SCRIPTS / "inventory-sandbox.sh"), "--subscription-id", sub,
                           "--tenant-id", tenant, "--expected-name", name, "--out", str(out)],
                          env=env, capture_output=True, text=True, cwd=str(out.parent if out.parent.exists() else "/"))


def calls(log: Path) -> list[list[str]]:
    return [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []


def collection(out: Path) -> dict:
    return {e["name"]: e for e in json.loads((out / "collection-report.json").read_text())}


# ------------------------------------------------------------------ R03: identity, no default change
def test_complete_run_verifies_identity_and_never_changes_default_subscription(stub, home):
    env, log = stub
    out = home / "inv-1"
    r = run_inventory(env, out)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "Inventory result: COMPLETE" in r.stdout
    assert SUB not in r.stdout and TENANT not in r.stdout          # IDs not echoed
    argv = calls(log)
    assert not any(a[:2] == ["account", "set"] for a in argv)
    tenant_level = (["version"], ["ad", "signed-in-user", "show"])
    for a in argv:
        if any(a[:len(t)] == t for t in tenant_level):
            continue
        if a[:1] == ["rest"]:
            continue  # request bodies are checked in test_graph_bodies_are_scoped_to_the_subscription
        assert SUB in " ".join(a), f"call without explicit subscription: {a}"
    assert set(collection(out)) == COLLECTIONS
    assert all(e["status"] == "ok" for e in collection(out).values())


def test_graph_bodies_are_scoped_to_the_subscription(stub, home, monkeypatch):
    seen = []

    def fake(body, workdir):
        seen.append(body)
        return 0, {"totalRecords": 0, "data": [], "resultTruncated": "false"}, ""

    monkeypatch.setattr(inv, "_az_rest", fake)
    inv.graph_query(SUB, "resources | project id", home)
    assert seen and all(b["subscriptions"] == [SUB] for b in seen)


@pytest.mark.parametrize("kwargs, message", [
    ({"tenant": "aaaaaaaa-bbbb-cccc-dddd-ffffffffffff"}, "tenant id mismatch"),
    ({"name": "sub-production"}, "expected 'sub-production'"),
    ({"sub": "not-a-guid"}, "is not a GUID"),
    ({"tenant": "x"}, "is not a GUID"),
])
def test_identity_mismatch_is_refused_before_anything_is_written(stub, home, kwargs, message):
    env, _ = stub
    out = home / "inv-refused"
    r = run_inventory(env, out, **kwargs)
    assert r.returncode == 2
    assert message in r.stderr
    assert not out.exists()


def test_inaccessible_subscription_is_refused(stub, home):
    env, _ = stub
    r = run_inventory(env, home / "inv-x", scenario="no_access")
    assert r.returncode == 2 and "not available" in r.stderr


# ------------------------------------------------------------------ R04: pagination
def test_resource_graph_follows_skip_token_across_pages(stub, home):
    env, _ = stub
    out = home / "inv-pages"
    assert run_inventory(env, out).returncode == 0
    res = json.loads((out / "resources.json").read_text())
    assert res["pages"] == 3 and res["complete"] is True
    assert [r["name"] for r in res["data"]] == ["r0", "r1", "r2"]


def test_truncated_result_without_token_is_reported_incomplete(stub, home):
    env, _ = stub
    out = home / "inv-trunc"
    r = run_inventory(env, out, scenario="graph_truncated")
    assert r.returncode == 3
    assert collection(out)["resources"]["status"] == "incomplete"
    assert "resultTruncated=true" in collection(out)["resources"]["detail"]


def test_row_count_disagreeing_with_total_records_is_incomplete(stub, home):
    env, _ = stub
    out = home / "inv-mismatch"
    r = run_inventory(env, out, scenario="total_mismatch")
    assert r.returncode == 3
    assert "totalRecords=2" in collection(out)["resources"]["detail"]


def test_page_limit_is_reported_incomplete(monkeypatch, home):
    monkeypatch.setattr(inv, "MAX_PAGES", 2)
    monkeypatch.setattr(inv, "_az_rest", lambda body, wd: (0, {"data": [{}], "$skipToken": "more"}, ""))
    r = inv.graph_query(SUB, "resources", home)
    assert r["complete"] is False and "stopped after 2 pages" in r["reason"]


# ------------------------------------------------------------------ R05: completeness report
def test_failed_queries_are_listed_and_exit_code_is_3(stub, home):
    env, _ = stub
    out = home / "inv-fail"
    r = run_inventory(env, out, scenario="graph_fail,budget_fail,bad_json,no_user")
    assert r.returncode == 3
    c = collection(out)
    assert set(c) == COLLECTIONS
    assert c["network-watchers"]["status"] == "failed"
    assert "UnsupportedOfferType" in c["budgets"]["detail"]
    assert c["defender-pricing"]["detail"] == "output was not valid JSON"
    assert c["my-role-assignments"]["status"] == "failed"
    assert c["vnets"]["status"] == "ok"                 # failures don't stop later collections
    assert "INCOMPLETE (4 of 15" in r.stdout


def test_sanitizer_flags_incomplete_inventory(stub, home, tmp_path):
    env, _ = stub
    out = home / "inv-san"
    run_inventory(env, out, scenario="budget_fail")
    dest = tmp_path / "evidence"
    s = subprocess.run([sys.executable, str(SCRIPTS / "sanitize-inventory.py"), str(out), str(dest)],
                       capture_output=True, text=True)
    assert s.returncode == 3
    summary = (dest / "inventory-summary.md").read_text()
    assert "**INCOMPLETE**" in summary
    assert SUB not in summary and TENANT not in summary and "someone@example.com" not in summary
    assert "vnets collection status: ok" in (dest / "existing-prefixes.txt").read_text()


def test_sanitizer_passes_complete_inventory(stub, home, tmp_path):
    env, _ = stub
    out = home / "inv-ok"
    run_inventory(env, out)
    dest = tmp_path / "evidence"
    s = subprocess.run([sys.executable, str(SCRIPTS / "sanitize-inventory.py"), str(out), str(dest)],
                       capture_output=True, text=True)
    assert s.returncode == 0, s.stderr
    text = (dest / "inventory-summary.md").read_text()
    assert "**COMPLETE**" in text and SUB not in text
    assert "10.0.0.0/16" in (dest / "existing-prefixes.txt").read_text()


# ------------------------------------------------------------------ R06: private output directory
def test_output_directory_and_files_are_owner_only(stub, home):
    env, _ = stub
    out = home / "inv-perm"
    assert run_inventory(env, out).returncode == 0
    assert stat.S_IMODE(out.stat().st_mode) == 0o700
    for f in out.rglob("*"):
        mode = stat.S_IMODE(f.stat().st_mode)
        assert mode & 0o077 == 0, f"{f} is accessible to group/others ({oct(mode)})"


def test_relative_path_refused(home):
    with pytest.raises(inv.DirError, match="absolute"):
        inv.prepare_dir("relative/inv")


def test_dotdot_refused(home):
    with pytest.raises(inv.DirError, match=r"'\.\.'"):
        inv.prepare_dir(str(home / "a" / ".." / "b"))


def test_inside_git_worktree_refused(home):
    repo = home / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    with pytest.raises(inv.DirError, match="git work tree"):
        inv.prepare_dir(str(repo / "nested" / "inv"))
    assert not (repo / "nested").exists()            # nothing created inside the repo


def test_symlink_refused(home, tmp_path):
    target = tmp_path / "elsewhere"
    target.mkdir()
    link = home / "link"
    link.symlink_to(target)
    with pytest.raises(inv.DirError, match="symlink"):
        inv.prepare_dir(str(link / "inv"))


def test_non_empty_existing_directory_refused(home):
    d = home / "used"
    d.mkdir(mode=0o700)
    (d / "old.json").write_text("{}")
    with pytest.raises(inv.DirError, match="already contains files"):
        inv.prepare_dir(str(d))


def test_group_or_world_writable_parent_refused(tmp_path):
    shared = tmp_path / "shared"
    shared.mkdir()
    shared.chmod(0o777)
    with pytest.raises(inv.DirError, match="writable by group or others"):
        inv.prepare_dir(str(shared / "inv"))


def test_existing_file_refused(home):
    f = home / "afile"
    f.write_text("x")
    with pytest.raises(inv.DirError, match="not a directory"):
        inv.prepare_dir(str(f))


def test_successful_prepare_creates_0700(home):
    p = inv.prepare_dir(str(home / "deep" / "inv"))
    assert stat.S_IMODE(p.stat().st_mode) == 0o700
    assert not any(p.iterdir())


def test_script_refuses_output_inside_repository(stub, home):
    env, log = stub
    repo = home / "repo2"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    r = run_inventory(env, repo / "inv")
    assert r.returncode == 2 and "git work tree" in r.stderr
    assert not (repo / "inv").exists()
    # identity was checked, but no inventory command ran
    assert [a[:2] for a in calls(log)] == [["account", "show"]]


# ------------------------------------------------------------------ R11: policy definitions collected read-only
def test_policy_definitions_are_fetched_with_get_only(stub, home):
    env, log = stub
    out = home / "inv-defs"
    assert run_inventory(env, out).returncode == 0
    defs = json.loads((out / "policy-definitions.json").read_text())
    assert defs["complete"] is True and len(defs["definitions"]) == 1
    gets = [a for a in calls(log) if a[:1] == ["rest"] and "get" in a]
    assert gets and all("policyDefinitions" in a[a.index("--url") + 1] for a in gets)
    assert not any(a[:1] == ["rest"] and a[a.index("--method") + 1] not in ("get", "post") for a in calls(log))


def test_policy_definition_failure_marks_inventory_incomplete(stub, home):
    env, _ = stub
    out = home / "inv-defs-fail"
    r = run_inventory(env, out, scenario="policydef_fail")
    assert r.returncode == 3
    assert collection(out)["policy-definitions"]["status"] == "incomplete"


# ------------------------------------------------------------------ real network ranges stay private
def test_public_sanitizer_withholds_ranges_and_writes_no_prefix_file(stub, home, tmp_path):
    env, _ = stub
    out = home / "inv-public"
    run_inventory(env, out)
    dest = tmp_path / "public"
    s = subprocess.run([sys.executable, str(SCRIPTS / "sanitize-inventory.py"), str(out), str(dest), "--public"],
                       capture_output=True, text=True)
    assert s.returncode == 0, s.stderr
    text = (dest / "inventory-summary.md").read_text()
    assert "10.0.0.0/16" not in text and "withheld (1 prefix(es))" in text
    assert not (dest / "existing-prefixes.txt").exists()


def test_private_sanitizer_refuses_git_work_tree(stub, home):
    env, _ = stub
    out = home / "inv-private"
    run_inventory(env, out)
    repo = home / "repo3"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    s = subprocess.run([sys.executable, str(SCRIPTS / "sanitize-inventory.py"), str(out), str(repo / "evidence")],
                       capture_output=True, text=True)
    assert s.returncode == 2 and "inside a git work tree" in s.stderr
    assert not (repo / "evidence").exists()


def test_private_sanitizer_output_is_owner_only(stub, home):
    env, _ = stub
    out = home / "inv-perm2"
    run_inventory(env, out)
    dest = home / "sanitized"
    subprocess.run([sys.executable, str(SCRIPTS / "sanitize-inventory.py"), str(out), str(dest)], check=True,
                   capture_output=True)
    for f in dest.iterdir():
        assert stat.S_IMODE(f.stat().st_mode) & 0o077 == 0, f
