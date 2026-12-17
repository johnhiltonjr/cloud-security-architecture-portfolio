"""Regression tests for verify-upstream-pins.sh (acceptance finding R02 / G2).

Everything is stubbed: no network. A fake "Bicep binary" writes a marker file if it is ever
executed, which proves that execution happens only after the published digest AND the
SHA-256 checksum both match.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "verify-upstream-pins.sh"
REAL_GIT = shutil.which("git")
CHECKOUT_SHA = "fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09"
WHEEL_SHA = "37a86b45efb9a47a61a36449063e8e18d0cab3161329fc099eb21783169c4f0c"
BICEP_COMMIT = "5c5b830cbb893cb3060c72c0a5e70554a992ba12"

WORKFLOW = """\
env:
  BICEP_VERSION: v0.50.24
  BICEP_SHA256: {pin}
jobs:
  static:
    steps:
{uses}
"""
DEFAULT_USES = f"      - uses: actions/checkout@{CHECKOUT_SHA} # v5.1.0\n"
DEFAULT_REQ = f"pytest==9.1.1 \\\n    --hash=sha256:{WHEEL_SHA}\n"


@pytest.fixture
def lab(tmp_path):
    """Build a throwaway repo, stub tools, a fake binary and a fake PyPI; return a runner."""
    repo = tmp_path / "repo"
    (repo / ".github/workflows").mkdir(parents=True)
    req = repo / "harbor-and-pine/enterprise-connectivity-digital-workplace/requirements-ci.txt"
    req.parent.mkdir(parents=True)
    subprocess.run([REAL_GIT, "init", "-q", str(repo)], check=True)

    marker = tmp_path / "BINARY_WAS_EXECUTED"
    binary = tmp_path / "fake-bicep"
    binary.write_text(f"#!/bin/sh\ntouch '{marker}'\necho 'Bicep CLI version 0.50.24 ({BICEP_COMMIT[:10]})'\n")
    binary.chmod(0o755)
    good_pin = hashlib.sha256(binary.read_bytes()).hexdigest()

    pypi = tmp_path / "pypi/pytest/9.1.1"
    pypi.mkdir(parents=True)
    (pypi / "json").write_text(json.dumps({"urls": [{"filename": "pytest-9.1.1-py3-none-any.whl",
                                                     "digests": {"sha256": WHEEL_SHA}}]}))

    bindir = tmp_path / "bin"
    bindir.mkdir()
    calls = tmp_path / "calls.log"
    (bindir / "gh").write_text(
        f'#!/bin/sh\necho "gh $*" >> "{calls}"\n'
        '[ -n "$STUB_GH_FAIL" ] && { echo "HTTP 404: Not Found (simulated)" >&2; exit 1; }\n'
        '[ "$1" = "api" ] || { echo "only gh api is expected" >&2; exit 9; }\n'
        'printf "%s" "$STUB_DIGEST"\n')
    (bindir / "curl").write_text(
        f'#!/bin/sh\necho "curl $*" >> "{calls}"\n[ -n "$STUB_CURL_FAIL" ] && exit 22\n'
        'while [ $# -gt 0 ]; do [ "$1" = "-o" ] && out="$2"; shift; done\ncp "$STUB_DOWNLOAD" "$out"\n')
    tags = {f"https://github.com/actions/checkout refs/tags/v5.1.0": CHECKOUT_SHA,
            f"https://github.com/Azure/bicep refs/tags/v0.50.24": BICEP_COMMIT}
    (bindir / "git").write_text(
        f'#!{sys.executable}\nimport json, os, sys\n'
        f'tags = {json.dumps(tags)}\n'
        'a = sys.argv[1:]\n'
        'if a[:1] == ["ls-remote"]:\n'
        '    url, refs = a[1], a[2:]\n'
        '    for r in refs:\n'
        '        sha = tags.get(f"{url} {r}")\n'
        '        if sha: print(f"{sha}\\t{r}")\n'
        '    sys.exit(0)\n'
        f'os.execv({REAL_GIT!r}, [{REAL_GIT!r}] + a)\n')
    for f in bindir.iterdir():
        f.chmod(0o755)

    def run(pin=None, digest="match", uses=DEFAULT_USES, requirements=DEFAULT_REQ, download=None, curl_fail=False,
            gh_fail=False):
        pin = good_pin if pin is None else pin
        (repo / ".github/workflows/ecdw-static.yml").write_text(WORKFLOW.format(pin=pin, uses=uses))
        req.write_text(requirements)
        env = {**os.environ, "PATH": f"{bindir}{os.pathsep}{os.environ['PATH']}",
               "STUB_DIGEST": f"sha256:{good_pin}" if digest == "match" else digest,
               "STUB_DOWNLOAD": str(download or binary), "STUB_CURL_FAIL": "1" if curl_fail else "",
               "STUB_GH_FAIL": "1" if gh_fail else "",
               "PYPI_JSON_BASE": f"file://{tmp_path / 'pypi'}"}
        if marker.exists():
            marker.unlink()
        calls.write_text("")
        r = subprocess.run(["bash", str(SCRIPT)], cwd=repo, env=env, capture_output=True, text=True)
        return r, marker.exists(), calls.read_text()

    return run, tmp_path


def test_all_pins_verified_and_binary_executed_only_after_checks(lab):
    run, _ = lab
    r, executed, _ = run()
    assert r.returncode == 0, r.stdout + r.stderr
    assert executed and "All pins verified" in r.stdout
    out = r.stdout
    assert out.index("pin = published release digest") < out.index("downloaded binary sha256 = pin") \
        < out.index("binary reports commit")


@pytest.mark.parametrize("digest, message", [
    ("", "published digest for bicep-linux-x64 v0.50.24 is unavailable"),
    ("null", "API returned null"),
    ("sha256:" + "0" * 64, "differs from published"),
])
def test_unavailable_or_mismatched_digest_stops_before_download(lab, digest, message):
    run, _ = lab
    r, executed, calls = run(digest=digest)
    assert r.returncode == 1 and message in r.stdout
    assert "aborted before any downloaded code was executed" in r.stdout
    assert not executed and "curl" not in calls            # nothing downloaded, nothing run


def test_checksum_mismatch_stops_before_execution(lab):
    run, tmp = lab
    tampered = tmp / "tampered"
    tampered.write_text("#!/bin/sh\ntouch /dev/null\n")
    r, executed, calls = run(download=tampered)              # published digest still equals the pin
    assert r.returncode == 1 and "downloaded file sha256" in r.stdout
    assert "curl" in calls and not executed


def test_download_failure_stops(lab):
    run, _ = lab
    r, executed, _ = run(curl_fail=True)
    assert r.returncode == 1 and "download of bicep-linux-x64" in r.stdout and not executed


def test_missing_bicep_pin_stops(lab):
    run, _ = lab
    r, executed, calls = run(pin="not-a-sha")
    assert r.returncode == 1 and "BICEP_SHA256 not found" in r.stdout
    assert not executed and "gh" not in calls


def test_zero_action_pins_is_a_failure(lab):
    run, _ = lab
    r, _, _ = run(uses="      - run: echo no actions\n")
    assert r.returncode == 1 and "zero SHA-pinned actions parsed" in r.stdout


def test_tag_pinned_action_is_a_failure(lab):
    run, _ = lab
    r, _, _ = run(uses=DEFAULT_USES + "      - uses: actions/setup-python@v5\n")
    assert r.returncode == 1 and "not pinned to a full commit SHA" in r.stdout


def test_action_sha_mismatch_is_a_failure(lab):
    run, _ = lab
    r, _, _ = run(uses=f"      - uses: actions/checkout@{'1' * 40} # v5.1.0\n")
    assert r.returncode == 1 and "upstream fbc6f399" in r.stdout


def test_zero_python_pins_is_a_failure(lab):
    run, _ = lab
    r, _, _ = run(requirements="# nothing pinned\n")
    assert r.returncode == 1 and "zero hash-pinned requirements parsed" in r.stdout


def test_unpinned_requirement_is_a_failure(lab):
    run, _ = lab
    r, _, _ = run(requirements=DEFAULT_REQ + "requests==2.32.0\n")
    assert r.returncode == 1 and "unpinned entries present" in r.stdout


def test_python_hash_mismatch_is_a_failure(lab):
    run, _ = lab
    r, _, _ = run(requirements=f"pytest==9.1.1 \\\n    --hash=sha256:{'a' * 64}\n")
    assert r.returncode == 1 and "pinned hash not among PyPI files" in r.stdout


def test_unavailable_pypi_metadata_is_a_failure(lab):
    run, _ = lab
    r, _, _ = run(requirements=f"iniconfig==9.9.9 \\\n    --hash=sha256:{'b' * 64}\n")
    assert r.returncode == 1 and "PyPI metadata unavailable" in r.stdout


def test_gh_api_error_is_shown_and_stops(lab):
    run, _ = lab
    r, executed, calls = run(gh_fail=True)
    assert r.returncode == 1 and "gh api exit 1" in r.stdout and "HTTP 404" in r.stdout
    assert not executed and "curl" not in calls


def test_digest_is_read_with_gh_api_not_release_view(lab):
    run, _ = lab
    r, _, calls = run()
    assert r.returncode == 0
    gh_calls = [l for l in calls.splitlines() if l.startswith("gh ")]
    assert gh_calls and all(l.startswith("gh api repos/Azure/bicep/releases/tags/v0.50.24") for l in gh_calls)
