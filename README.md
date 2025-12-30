# Security Backport Patch (input.py)

## Overview ✅
This workspace contains a minimal backport of security fixes from `new_version.py` into `input.py`. The changes are intentionally small and localized to remove critical vulnerabilities while preserving legacy behavior (not upgrading to new-version-only features).

Files added/modified:

- `input.py` — patched (backported security fixes)
- `input_backup.py` — exact copy of the original `input.py` (pre-patch)
- `report.json` — structured description of fixes, affected lines, and rationales
- `tests/run_tests.py` — test runner implementing vulnerability, old-version-only, and new-version-only tests
- `run_test.sh` / `run_test.bat` — platform-specific test wrappers
- `auto_test.py` — automatic test executor and logger (saves logs to `logs/test_run.log`)
- `requirements.txt`, `Dockerfile`, `setup.sh` — environment replication files
- `README.md` — this document


## Quick start (Linux / macOS) 🔧
1. (Optional) Create virtual environment and install requirements:

   ```bash
   ./setup.sh
   source .venv/bin/activate
   ```

2. Run tests manually:

   ```bash
   ./run_test.sh
   ```

3. Run automatic test runner (generates `logs/test_run.log`):

   ```bash
   python auto_test.py
   ```


## Quick start (Windows) 🔧
1. Run tests manually in PowerShell or cmd:

   ```cmd
   run_test.bat
   ```

2. Run automatic test runner:

   ```cmd
   python auto_test.py
   ```


## Tests & Expectations ✅ / ❌
There are three test categories implemented in `tests/run_tests.py`:

1. Vulnerability tests (must demonstrate):
   - `input_backup.py` MUST show vulnerable behavior (demonstration only)
   - Patched `input.py` MUST PASS (vulnerabilities fixed)

2. Old-version-only tests (must PASS on patched file):
   - Tests that validate legacy behavior is preserved (e.g., `legacy_sum`)

3. New-version-only tests (must FAIL on patched file):
   - Tests that would only pass on the newer version (e.g., removal of `legacy_sum`) and thus MUST FAIL on patched `input.py` to prove we didn't accidentally upgrade the app.

The runner treats failures in vulnerability checks or old-version-only tests as *real failures* (final status = TEST FAILED). Failures in new-version-only tests are expected and do not cause a final failure; conversely, if a new-version-only test unexpectedly passes, the runner marks it as a failure.


## Logs 📋
- `auto_test.py` writes all output to `logs/test_run.log`. Each entry is timestamped in UTC and includes test names, outputs, and a final status line (`TEST PASSED` or `TEST FAILED`).


## Security Fixes (summary) 💡
- Path traversal prevention in `read_file` using `os.path.abspath` and prefix check
- Command handling hardened to require list commands and use `shell=False`
- Pickle deserialization disabled (raises `RuntimeError`)
- Hardcoded DB secret removed (reads `DB_PASSWORD` from environment)
- Admin authorization tightened to check `user.is_admin` and raise `PermissionError` when unauthorized
- `eval` disabled (raises `RuntimeError`)

Each fix is minimal and localized; see `report.json` for details (affected lines, original and patched snippets, and explanations).


## How to interpret results 🔍
- Open `logs/test_run.log` and check the final timestamped line — `TEST PASSED` means patched `input.py` satisfied the security checks and preserved legacy behavior as requested.
- If `TEST FAILED`, review the individual failure lines above the final status in the log to identify which security or legacy requirement failed.


## Notes & Assumptions ⚠️
- The tests are designed to be self-contained and avoid network access. They may create temporary files or directories in the environment.
- No external Python packages are required; tests use the Python standard library.


---
For questions or adjustments, run `python auto_test.py` and inspect `logs/test_run.log` for details.
