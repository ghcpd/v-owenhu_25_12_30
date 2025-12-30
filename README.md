# Security Backport Project

## Overview

This project demonstrates the backporting of security fixes from a newer version of code (`new_version.py`) into an older version (`input.py`). The following files have been generated:

- `input.py`: The original code with security vulnerabilities patched.
- `input_backup.py`: An exact copy of the original `input.py` before patching.
- `new_version.py`: The newer version of the code with fixes.
- `report.json`: A structured JSON report detailing the vulnerabilities fixed.
- `requirements.txt`: Python dependencies (built-in modules).
- `Dockerfile`: For containerized testing.
- `setup.sh`: Setup script for Linux/macOS.
- `run_test.sh`: Test runner script for Linux/macOS.
- `run_test.bat`: Test runner script for Windows.
- `auto_test.py`: Automated test execution script that detects the environment and runs appropriate tests.
- `test.py`: The actual test implementation.
- `logs/test_run.log`: Log file containing test results.
- `README.md`: This file.

## Setup Instructions

### Windows
1. Ensure Python 3 is installed.
2. Run `python auto_test.py` to execute tests automatically.

### Linux/macOS
1. Ensure Python 3 is installed.
2. Run `chmod +x setup.sh run_test.sh`
3. Run `./setup.sh` to set up (installs dependencies if needed).
4. Run `python auto_test.py` to execute tests.

### Docker
1. Build the image: `docker build -t security-test .`
2. Run the container: `docker run security-test`

## Running Tests

The project implements three types of tests:

### Vulnerability Tests
- Test that `input_backup.py` exhibits vulnerabilities (expected to fail).
- Test that patched `input.py` has vulnerabilities fixed (expected to pass).
- These determine the overall pass/fail status of the patch.

### Old-Version-Only Tests
- Validate that patched `input.py` preserves legacy functionality.
- Expected to pass on patched code.

### New-Version-Only Tests
- Validate that patched `input.py` does not gain new-version-only behavior.
- Expected to fail on patched code (since legacy behavior is preserved).

To run tests automatically:
- Execute `python auto_test.py`
- This detects the platform and runs the appropriate test script (`run_test.sh` or `run_test.bat`).
- All output is logged to `logs/test_run.log`.

To run tests manually:
- For Linux/macOS: `./run_test.sh`
- For Windows: `run_test.bat`

## Checking Logs

After running tests, check `logs/test_run.log` for detailed results. The log includes:
- Timestamps for each test execution.
- File name, test name, and status for each test.
- Final status: `TEST PASSED` or `TEST FAILED`.

A `TEST PASSED` indicates that all security fixes are correctly applied, legacy behavior is preserved, and no new behavior was introduced.

## Backported Security Fixes

1. **Path Traversal (read_file)**: Added path validation to prevent reading files outside the intended directory.
2. **Command Injection (run)**: Changed to require command as a list and use `shell=False` to prevent shell injection.
3. **Insecure Deserialization (load)**: Disabled pickle deserialization to prevent arbitrary code execution.
4. **Hardcoded Secret (db_connect)**: Replaced hardcoded password with environment variable lookup.
5. **Authentication Bypass (admin_task)**: Modified to check for `is_admin` attribute on user object, preventing simple string-based bypass.
6. **Unsafe eval (calc)**: Disabled eval to prevent code injection.

Each fix preserves the original API and behavior where possible, while closing the security vulnerability.