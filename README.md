# input.py — security backport (minimal, legacy-preserving fixes) ✅

## Overview

This workspace contains a minimal security backport of vulnerabilities present in `input.py` using `new_version.py` as reference. Fixes are intentionally small and localized so legacy behavior and APIs remain available where practical (see `legacy_sum`).

Files added/modified

- `input.py` — patched (minimal security fixes)
- `input_backup.py` — exact byte-for-byte backup of the original `input.py`
- `report.json` — structured report describing each fix
- `auto_test.py` — automatic test runner (cross-platform)
- `run_test.sh` / `run_test.bat` — platform-specific test runners
- `setup.sh` — setup script for Linux/macOS
- `Dockerfile` — containerized test environment
- `requirements.txt` — Python deps (empty; stdlib used)
- `logs/test_run.log` — test run output (created when tests are executed)


## Purpose of the patch (short)
- Close path traversal, command-injection, unsafe-eval, insecure-deserialization, hardcoded-secret, and auth-bypass issues
- Preserve legacy behavior where explicitly required (e.g. `legacy_sum`) or where migration would be breaking
- Keep changes minimal and localized (small diffs)


## Quick start — run tests (Linux/macOS)
1. Prepare environment (optional):

   ./setup.sh

2. Run the automated test-suite:

   ./run_test.sh

3. Inspect logs:

   less logs/test_run.log


## Quick start — run tests (Windows)
1. Run tests:

   run_test.bat

2. Inspect logs at `logs\test_run.log`


## What the tests do (three categories)
1. Vulnerability tests (patched MUST pass): demonstrate exploits against `input_backup.py` and verify the patched `input.py` mitigates them.
2. Old-version-only tests (patched MUST pass): verify legacy behaviors are preserved (e.g. `legacy_sum`, `admin_task('admin')`, simple string `run`).
3. New-version-only tests (patched MUST FAIL): ensure the patch did not accidentally upgrade the module to match `new_version.py` in unrelated ways.


## How to interpret results
- Check `logs/test_run.log` for timestamped, per-test results.
- Final summary includes either `TEST PASSED` or `TEST FAILED`.
- Only failures in the patched module (vulnerability or legacy-preservation tests) count toward `TEST FAILED`.
  Failures observed on `input_backup.py` are expected (they demonstrate the original vulnerabilities).


## How the fixes preserve legacy behavior (short)
- Path traversal: legitimate relative reads inside `BASE_DIR` still work.
- Command execution: simple string commands still work; obvious shell-injection patterns are blocked.
- Pickle: deserialization is disabled by default but can be re-enabled explicitly via `ENABLE_PICKLE=1` (opt-in).
- Hardcoded secret: `DB_PASSWORD` env var is preferred; legacy return preserved when env var is absent to avoid breaking existing callers.
- Auth: `admin_task("admin")` remains supported; malicious objects that only override `__eq__` are rejected.
- `legacy_sum` remains untouched.


## Reproduction / Docker
Build & run the test container:

    docker build -t input-patch .
    docker run --rm input-patch


## Notes & recommendations
- The patch was intentionally conservative: where a strict behavioral change would be breaking, the fix is implemented so operators can adopt secure configuration without immediate breakage.
- For full hardening, consider removing legacy fallbacks (e.g. hardcoded secret fallback) in a coordinated release.

