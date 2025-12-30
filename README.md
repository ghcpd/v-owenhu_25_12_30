# Backported security fixes for input.py

Overview
- input.py: patched with minimal security fixes (path traversal, command injection prevention, disabled pickle, removed hardcoded secret, stricter admin check, disabled eval). The legacy function `legacy_sum` remains unchanged.
- input_backup.py: exact copy of the original, vulnerable `input.py` for demonstration.
- report.json: structured explanation of each fix.
- tests/: test harness and test runner verifying the patch behavior.
- auto_test.py: detects environment and runs platform test script, writing logs to `logs/test_run.log`.
- run_test.sh / run_test.bat: platform-specific test runners.
- Dockerfile / setup.sh / requirements.txt: environment replication helpers.

How to set up
1. (Optional) Create a virtual environment and activate it.
2. Install requirements (none required for core tests):
   - Linux/macOS: `./setup.sh`
   - Windows: `python -m pip install --upgrade pip`

Running tests
- Linux/macOS:
  - `./run_test.sh`
  - or `python auto_test.py` (auto-detects platform and runs `run_test.sh`)
- Windows:
  - `run_test.bat`
  - or `python auto_test.py`

What the tests do
1. Vulnerability tests
   - Confirm `input_backup.py` still exhibits vulnerable behavior (expected to show the vulnerability).
   - Confirm `input.py` (patched) blocks the vulnerabilities.
2. Old-version-only tests
   - Confirm legacy behavior (`legacy_sum`) is preserved in the patched file.
3. New-version-only tests
   - Confirm patched `input.py` does NOT match behaviors that are unique to `new_version.py` (for example: `legacy_sum` must NOT be removed). These tests are expected to FAIL on the patched file — that is intentional.

Log file
- Tests write output to `logs/test_run.log` when using `auto_test.py`.
- The final status line in the log will be `TEST PASSED` or `TEST FAILED`.

Backported fixes (summary)
- Path traversal: validate and resolve requested path inside `BASE_DIR`.
- Command execution: disallow shell=True and require list commands.
- Insecure deserialization: disable `pickle.loads`.
- Hardcoded secret: read from `DB_PASSWORD` environment variable.
- Authentication bypass: require `user.is_admin` attribute.
- Unsafe eval: disable `eval` usage.

Notes
- Changes are intentionally minimal and localized to address only the vulnerabilities fixed in `new_version.py`.
- `legacy_sum` was preserved exactly as required.
