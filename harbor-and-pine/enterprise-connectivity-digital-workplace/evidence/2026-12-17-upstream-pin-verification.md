# Evidence: upstream verification of pinned CI dependencies — 2026-12-17

| Field | Value |
|---|---|
| Evidence type | Observed (supply-chain metadata). Not a CI run on GitHub. |
| Executed by | Claude, isolated Linux workspace, 2026-12-17 (America/Chicago) |
| Re-run procedure | `scripts/sprint0/verify-upstream-pins.sh` (repo root; needs `gh` for the Bicep digest) |

## GitHub Actions

| Action | Pinned SHA | Upstream tag → commit (`git ls-remote`) | Runtime | Result |
|---|---|---|---|---|
| `actions/checkout` | `fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09` | `refs/tags/v5.1.0` → same SHA | node24 | **Verified.** Newer majors exist (v6.x, v7.0.1); not adopted in this change. |
| `actions/setup-python` | `a26af69be951a213d495a4c3e4e4022e16d87065` | `refs/tags/v5.6.0` → same SHA | **node20** | Verified, but **removed**: GitHub is retiring the Node 20 runtime, and the runner's preinstalled Python is enough for static tests. The workflow now pins `ubuntu-24.04` and asserts Python ≥ 3.10. |

## Bicep CLI v0.50.24 (`bicep-linux-x64`)

| Check | Result |
|---|---|
| Tag → commit | `refs/tags/v0.50.24` → `5c5b830cbb893cb3060c72c0a5e70554a992ba12` (`git ls-remote https://github.com/Azure/bicep`) |
| Binary self-report | `Bicep CLI version 0.50.24 (5c5b830cbb)`, matching the tag commit |
| SHA-256 of two independent downloads from the release URL | `34ed5bae619f0f3ed2a131ea8b297a4a7236ca848ff31118a36732b52885a01f` (identical) |
| Published release-asset digest | **Verified on Beehive, December 17, 2026.** G2 follow-up `49ff494` uses `gh api` to retrieve the published digest. Verification exited 0. |

```text
== GitHub Actions
OK    actions/checkout v5.1.0 = fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09
== Bicep
OK    bicep-linux-x64 v0.50.24: pin = published release digest
OK    downloaded binary sha256 = pin
OK    binary reports commit 5c5b830cbb = tag v0.50.24
== Python (PyPI)
OK    iniconfig==2.3.1 (iniconfig-2.3.1-py3-none-any.whl)
OK    packaging==26.4 (packaging-26.4-py3-none-any.whl)
OK    pluggy==1.7.0 (pluggy-1.7.0-py3-none-any.whl)
OK    pygments==2.21.0 (pygments-2.21.0-py3-none-any.whl)
OK    pytest==9.1.1 (pytest-9.1.1-py3-none-any.whl)

All pins verified against upstream.
exit 0
```

## Python test dependencies (`requirements-ci.txt`, installed with `--require-hashes --no-deps --only-binary=:all:`)

| Package | Wheel | SHA-256 = PyPI `digests.sha256` |
|---|---|---|
| pytest 9.1.1 | `pytest-9.1.1-py3-none-any.whl` | `37a86b45…69c4f0c`, match |
| pluggy 1.7.0 | `pluggy-1.7.0-py3-none-any.whl` | `7dd7b0d8…4f9bec`, match |
| packaging 26.4 | `packaging-26.4-py3-none-any.whl` | `81383611…4233ea2`, match |
| iniconfig 2.3.1 | `iniconfig-2.3.1-py3-none-any.whl` | `9121e2c1…790d7a7`, match |
| pygments 2.21.0 | `pygments-2.21.0-py3-none-any.whl` | `2363c69b…69137d9`, match |

The dependency set is pytest 9.1.1's complete transitive closure for CPython 3.12 on Linux, resolved with `pip download --only-binary=:all:`.

## Limitations

Tag-to-SHA checks prove the pin matches what upstream calls that version today. They don't prove the upstream code is trustworthy. Lightweight tags can be moved upstream; pinning by SHA protects this workflow from that.
