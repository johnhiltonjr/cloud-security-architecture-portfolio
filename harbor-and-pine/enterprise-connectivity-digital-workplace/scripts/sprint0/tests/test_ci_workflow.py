"""Regression tests for the ECDW static CI workflow (G3).

Text-based on purpose: the hash-pinned CI environment has no YAML library, and these checks only
need to prove (1) the review branch names trigger CI and (2) the workflow stays static-only.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[5]
WF = ROOT / ".github/workflows/ecdw-static.yml"


def _push_branches(text: str) -> list[str]:
    block = text.split("\n  push:", 1)[1].split("\n  workflow_dispatch:", 1)[0]
    m = re.search(r"branches:\s*\[([^\]]*)\]", block)
    return [b.strip().strip('"\'') for b in m.group(1).split(",")] if m else []


def _gh_glob(pattern: str, ref: str) -> bool:
    """GitHub branch filter semantics: ** matches any characters incl. '/', * matches any except '/'."""
    rx = re.escape(pattern).replace(r"\*\*", ".*").replace(r"\*", "[^/]*")
    return re.fullmatch(rx, ref) is not None


@pytest.fixture(scope="module")
def text():
    return WF.read_text()


@pytest.mark.parametrize("branch", ["review/r01-r19", "sprint0/ecdw-readiness", "feature/hp-ecdw-bicep-foundation", "main"])
def test_push_triggers_for_review_and_delivery_branches(text, branch):
    patterns = _push_branches(text)
    assert patterns, "push.branches not found"
    assert any(_gh_glob(p, branch) for p in patterns), f"{branch} would not trigger CI; patterns={patterns}"


@pytest.mark.parametrize("branch", ["feature/other-project", "hotfix/x"])
def test_unrelated_branches_do_not_trigger_on_push(text, branch):
    assert not any(_gh_glob(p, branch) for p in _push_branches(text))


def test_path_filter_still_scopes_to_ecdw(text):
    assert '"harbor-and-pine/enterprise-connectivity-digital-workplace/**"' in text


def test_workflow_remains_static_only(text):
    assert re.search(r"^permissions:\s*\n\s+contents:\s*read\s*$", text, re.M)
    code = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))
    forbidden = ["id-token", "azure/login", "${{ secrets.", "az deployment", "az group", "terraform apply",
                 "environment:", "contents: write"]
    found = [f for f in forbidden if f in code]
    assert not found, f"static-only design violated: {found}"


def test_every_action_is_sha_pinned(text):
    uses = re.findall(r"uses:\s*(\S+)", text)
    assert uses and all(re.search(r"@[0-9a-f]{40}$", u) for u in uses), uses
