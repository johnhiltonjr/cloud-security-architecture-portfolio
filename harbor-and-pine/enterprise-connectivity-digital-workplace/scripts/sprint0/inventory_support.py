"""Support functions for inventory-sandbox.sh (read-only Azure inventory).

Subcommands
  prepare-dir <path>                    validate and create the private output directory
  graph --subscription-id ID --name N --query KQL --out-dir DIR
                                        paginated Azure Resource Graph query via `az rest`
  record --out-dir DIR --name N --status S --exit-code C [--records R] [--detail D]
                                        append one entry to collection-report.json
  report --out-dir DIR                  print the completeness report; exit 3 if incomplete

Nothing here creates, changes or deletes Azure resources. `az rest` is used only
with POST to the Resource Graph *query* endpoint, which is read-only.
"""
from __future__ import annotations

import argparse
import json
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

GRAPH_URL = "https://management.azure.com/providers/Microsoft.ResourceGraph/resources?api-version=2022-10-01"
MAX_PAGES = 200
GUID_RE = __import__("re").compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
EXIT_OK, EXIT_ERROR, EXIT_USAGE, EXIT_INCOMPLETE = 0, 1, 2, 3


class DirError(Exception):
    pass


# ---------------------------------------------------------------- output directory
def _inside_git_worktree(path: Path) -> bool:
    r = subprocess.run(["git", "-C", str(path), "rev-parse", "--is-inside-work-tree"],
                       capture_output=True, text=True)
    return r.returncode == 0 and r.stdout.strip() == "true"


def _nearest_existing(path: Path) -> Path:
    p = path
    while not p.exists():
        if p.parent == p:
            break
        p = p.parent
    return p


def prepare_dir(raw: str) -> Path:
    """Create a private (0700, owner-only) directory outside any git work tree.

    Rejects: relative paths, '..' components, symlinks anywhere on the path,
    existing non-empty directories, parents writable by group/others, and any
    location inside a git work tree. Raises DirError with the reason.
    """
    if not raw or not os.path.isabs(raw):
        raise DirError("output path must be absolute")
    if ".." in Path(raw).parts:
        raise DirError("output path must not contain '..'")
    path = Path(raw)

    # No symlinks on any existing component (prevents redirecting output elsewhere).
    for part in [path, *path.parents]:
        if part.is_symlink():
            raise DirError(f"symlink on output path: {part}")

    anchor = _nearest_existing(path)
    if not anchor.is_dir():
        raise DirError(f"nearest existing ancestor is not a directory: {anchor}")
    if _inside_git_worktree(anchor):
        raise DirError(f"{anchor} is inside a git work tree; use a private folder outside any repository")
    st = anchor.stat()
    if anchor != path and (st.st_mode & (stat.S_IWGRP | stat.S_IWOTH)):
        raise DirError(f"parent {anchor} is writable by group or others; choose a folder under your home directory")
    if anchor != path and st.st_uid not in (os.getuid(), 0):
        raise DirError(f"parent {anchor} is owned by another user")

    if path.exists():
        if not path.is_dir():
            raise DirError(f"{path} exists and is not a directory")
        if any(path.iterdir()):
            raise DirError(f"{path} already contains files; use a new, empty folder per inventory run")
    else:
        old = os.umask(0o077)
        try:
            path.mkdir(parents=True, mode=0o700)
        except OSError as exc:
            raise DirError(f"cannot create {path}: {exc}") from exc
        finally:
            os.umask(old)

    os.chmod(path, 0o700)
    st = path.lstat()
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
        raise DirError(f"{path} is not a real directory after creation")
    if st.st_uid != os.getuid():
        raise DirError(f"{path} is not owned by the current user")
    if stat.S_IMODE(st.st_mode) != 0o700:
        raise DirError(f"{path} has mode {oct(stat.S_IMODE(st.st_mode))}, expected 0o700")
    if _inside_git_worktree(path):
        raise DirError(f"{path} is inside a git work tree")
    probe = path / ".write-test"
    try:
        probe.write_text("ok")
        probe.unlink()
    except OSError as exc:
        raise DirError(f"{path} is not writable: {exc}") from exc
    return path.resolve()


# ---------------------------------------------------------------- Resource Graph
def _az_rest(body: dict, workdir: Path) -> tuple[int, dict | None, str]:
    fd, tmp = tempfile.mkstemp(prefix=".graph-body-", suffix=".json", dir=workdir)
    try:
        with os.fdopen(fd, "w") as fh:
            json.dump(body, fh)
        r = subprocess.run(["az", "rest", "--method", "post", "--url", GRAPH_URL, "--body", f"@{tmp}",
                            "--output", "json"], capture_output=True, text=True)
    finally:
        os.unlink(tmp)
    if r.returncode != 0:
        return r.returncode, None, r.stderr
    try:
        return 0, json.loads(r.stdout or "{}"), r.stderr
    except json.JSONDecodeError as exc:
        return EXIT_ERROR, None, f"unparseable response: {exc}"


def graph_query(subscription_ids, query: str, workdir: Path) -> dict:
    """Run a Resource Graph query and follow $skipToken until exhausted.

    Returns {"data": [...], "pages": n, "totalRecords": t|None, "complete": bool,
             "reason": str, "exit_code": int}. `complete` is False when any page
    fails, a page reports resultTruncated without a $skipToken, the page limit is
    hit, or the row count disagrees with totalRecords.
    """
    subs = [subscription_ids] if isinstance(subscription_ids, str) else list(subscription_ids or [])
    subs = [x.strip() for x in subs if x and x.strip()]
    if not subs or not all(GUID_RE.match(x) for x in subs):
        return {"data": [], "pages": 0, "totalRecords": None, "complete": False,
                "reason": "no valid explicit subscription IDs supplied", "exit_code": EXIT_USAGE}
    rows: list = []
    pages, total, token = 0, None, None
    while True:
        options = {"resultFormat": "objectArray"}
        if token:
            options["$skipToken"] = token
        # Always scoped to explicit subscription IDs; there is deliberately no tenant-wide mode (R09).
        body = {"subscriptions": subs, "query": query, "options": options}
        rc, resp, err = _az_rest(body, workdir)
        if rc != 0 or resp is None:
            return {"data": rows, "pages": pages, "totalRecords": total, "complete": False,
                    "reason": f"page {pages + 1} failed: {err.strip()[:500]}", "exit_code": rc or EXIT_ERROR}
        pages += 1
        rows += resp.get("data") or []
        if total is None and resp.get("totalRecords") is not None:
            total = int(resp["totalRecords"])
        token = resp.get("$skipToken")
        truncated = str(resp.get("resultTruncated", "false")).lower() == "true"
        if not token:
            if truncated:
                return {"data": rows, "pages": pages, "totalRecords": total, "complete": False,
                        "reason": "service reported resultTruncated=true without a $skipToken",
                        "exit_code": EXIT_INCOMPLETE}
            break
        if pages >= MAX_PAGES:
            return {"data": rows, "pages": pages, "totalRecords": total, "complete": False,
                    "reason": f"stopped after {MAX_PAGES} pages", "exit_code": EXIT_INCOMPLETE}
    if total is not None and total != len(rows):
        return {"data": rows, "pages": pages, "totalRecords": total, "complete": False,
                "reason": f"received {len(rows)} rows but totalRecords={total}", "exit_code": EXIT_INCOMPLETE}
    return {"data": rows, "pages": pages, "totalRecords": total, "complete": True, "reason": "", "exit_code": 0}


# ---------------------------------------------------------------- policy definitions (R11)
POLICY_API = "2023-04-01"


def _az_get(resource_id: str) -> tuple[int, dict | None, str]:
    r = subprocess.run(["az", "rest", "--method", "get", "--url",
                        f"https://management.azure.com{resource_id}?api-version={POLICY_API}", "--output", "json"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return r.returncode, None, r.stderr
    try:
        return 0, json.loads(r.stdout or "{}"), ""
    except json.JSONDecodeError as exc:
        return EXIT_ERROR, None, f"unparseable response: {exc}"


def fetch_policy_definitions(out_dir: Path) -> dict:
    """Read-only GET of every policy (set) definition referenced by the collected assignments,
    including initiative members. Returns {"definitions": {id_lower: def}, "failed": [...], "complete": bool}."""
    src = out_dir / "policy-assignments.json"
    if not src.exists():
        return {"definitions": {}, "failed": ["policy-assignments.json missing"], "complete": False}
    assignments = json.loads(src.read_text())
    queue = sorted({a.get("policyDefinitionId", "") for a in assignments if a.get("policyDefinitionId")})
    defs: dict[str, dict] = {}
    failed: list[str] = []
    while queue:
        pid = queue.pop(0)
        if pid.lower() in defs:
            continue
        rc, body, err = _az_get(pid)
        if rc != 0 or body is None:
            failed.append(f"{pid}: {err.strip()[:200]}")
            continue
        defs[pid.lower()] = body
        for member in (body.get("properties") or {}).get("policyDefinitions") or []:
            mid = member.get("policyDefinitionId")
            if mid and mid.lower() not in defs:
                queue.append(mid)
    return {"definitions": defs, "failed": failed, "complete": not failed}


# ---------------------------------------------------------------- completeness report
def _report_path(out_dir: Path) -> Path:
    return out_dir / "collection-report.json"


def record(out_dir: Path, name: str, status: str, exit_code: int, records: int | None, detail: str) -> None:
    p = _report_path(out_dir)
    entries = json.loads(p.read_text()) if p.exists() else []
    entries.append({"name": name, "status": status, "exit_code": exit_code,
                    "records": records, "detail": detail[:500]})
    old = os.umask(0o077)
    try:
        p.write_text(json.dumps(entries, indent=2))
    finally:
        os.umask(old)


def report(out_dir: Path, expected: list[str] | None = None) -> int:
    p = _report_path(out_dir)
    entries = json.loads(p.read_text()) if p.exists() else []
    seen = {e["name"] for e in entries}
    for name in expected or []:
        if name not in seen:
            entries.append({"name": name, "status": "not-run", "exit_code": None, "records": None,
                            "detail": "collection step did not run"})
    bad = [e for e in entries if e["status"] != "ok"]
    print("\nCollection completeness report")
    print(f"{'query':<24} {'status':<11} {'exit':>4} {'records':>8}  detail")
    for e in entries:
        rec = "-" if e["records"] is None else str(e["records"])
        code = "-" if e["exit_code"] is None else str(e["exit_code"])
        print(f"{e['name']:<24} {e['status']:<11} {code:>4} {rec:>8}  {e['detail'][:80]}")
    verdict = "COMPLETE" if not bad else f"INCOMPLETE ({len(bad)} of {len(entries)} collections not ok)"
    print(f"\nInventory result: {verdict}")
    p.write_text(json.dumps(entries, indent=2))
    return EXIT_OK if not bad else EXIT_INCOMPLETE


# ---------------------------------------------------------------- CLI
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("prepare-dir"); p1.add_argument("path")
    p2 = sub.add_parser("graph")
    for a in ("--name", "--query", "--out-dir"):
        p2.add_argument(a, required=True)
    scope = p2.add_mutually_exclusive_group(required=True)
    scope.add_argument("--subscription-id")
    scope.add_argument("--subscription-ids", help="comma-separated, explicitly authorized subscription IDs")
    p3 = sub.add_parser("record")
    for a in ("--out-dir", "--name", "--status"):
        p3.add_argument(a, required=True)
    p3.add_argument("--exit-code", type=int, required=True)
    p3.add_argument("--records", type=int)
    p3.add_argument("--detail", default="")
    p4 = sub.add_parser("report"); p4.add_argument("--out-dir", required=True); p4.add_argument("--expected", nargs="*")
    p5 = sub.add_parser("policy-defs"); p5.add_argument("--out-dir", required=True)
    args = ap.parse_args(argv)

    if args.cmd == "policy-defs":
        out = Path(args.out_dir)
        res = fetch_policy_definitions(out)
        old = os.umask(0o077)
        try:
            (out / "policy-definitions.json").write_text(json.dumps(res, indent=2))
        finally:
            os.umask(old)
        status = "ok" if res["complete"] else "incomplete"
        record(out, "policy-definitions", status, 0 if res["complete"] else EXIT_INCOMPLETE,
               len(res["definitions"]), "; ".join(res["failed"])[:500] or "all referenced definitions fetched")
        return EXIT_OK if res["complete"] else EXIT_INCOMPLETE

    if args.cmd == "prepare-dir":
        try:
            print(prepare_dir(args.path))
            return EXIT_OK
        except DirError as exc:
            print(f"Refusing output directory: {exc}", file=sys.stderr)
            return EXIT_USAGE
    if args.cmd == "graph":
        out = Path(args.out_dir)
        ids = args.subscription_id or [x for x in (args.subscription_ids or "").split(",")]
        result = graph_query(ids, args.query, out)
        old = os.umask(0o077)
        try:
            (out / f"{args.name}.json").write_text(json.dumps(result, indent=2))
        finally:
            os.umask(old)
        status = "ok" if result["complete"] else ("incomplete" if result["exit_code"] == EXIT_INCOMPLETE else "failed")
        record(out, args.name, status, result["exit_code"], len(result["data"]),
               result["reason"] or f"{result['pages']} page(s)")
        return result["exit_code"]
    if args.cmd == "record":
        record(Path(args.out_dir), args.name, args.status, args.exit_code, args.records, args.detail)
        return EXIT_OK
    if args.cmd == "report":
        return report(Path(args.out_dir), args.expected)
    return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
