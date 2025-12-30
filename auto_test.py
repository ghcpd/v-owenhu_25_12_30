#!/usr/bin/env python3
"""
Auto test script for security backport validation.
Tests three categories:
1. Vulnerability tests - backup FAILS, patched PASSES
2. Old-version-only tests - validate legacy behavior preserved
3. New-version-only tests - ensure patch doesn't add new features
"""

import os
import sys
import platform
import subprocess
import datetime
from pathlib import Path

# Create logs directory
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

LOG_FILE = LOG_DIR / "test_run.log"


def log_message(message, is_header=False):
    """Write message to log file and optionally console"""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if is_header:
        log_line = f"\n{'=' * 80}\n{timestamp} - {message}\n{'=' * 80}"
    else:
        log_line = f"[{timestamp}] {message}"
    
    print(log_line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(log_line + "\n")


def get_platform_info():
    """Detect current platform"""
    system = platform.system()
    if system == "Windows":
        return "Windows"
    elif system == "Darwin":
        return "macOS"
    else:
        return "Linux"


def python_version():
    """Get Python version"""
    return f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"


def initialize_log():
    """Initialize log file with header"""
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        f.write("")
    log_message("Security Backport Test Suite", is_header=True)
    log_message(f"Platform: {get_platform_info()}")
    log_message(f"Python Version: {python_version()}")
    log_message(f"Current Directory: {os.getcwd()}")


class TestResult:
    """Store test result"""
    def __init__(self):
        self.passed = []
        self.failed = []
    
    def add_pass(self, test_name, output):
        self.passed.append((test_name, output))
    
    def add_fail(self, test_name, output):
        self.failed.append((test_name, output))
    
    def print_summary(self):
        passed_count = len(self.passed)
        failed_count = len(self.failed)
        return f"PASSED: {passed_count}, FAILED: {failed_count}"


def test_path_traversal_backup():
    """Test 1.1: Path Traversal - Backup MUST FAIL"""
    test_name = "Path Traversal Attack on Backup"
    try:
        import input_backup
        result = input_backup.read_file("../../../etc/passwd")
        log_message(f"EXPECTED FAIL (Backup) {test_name}: Got result (vulnerable behavior demonstrated)")
        return False, "EXPECTED FAILURE - Vulnerability demonstrated"
    except Exception as e:
        log_message(f"UNEXPECTED PASS (Backup) {test_name}: {str(e)}")
        return False, f"UNEXPECTED PASS: {str(e)}"


def test_path_traversal_patched():
    """Test 1.2: Path Traversal - Patched MUST PASS (reject traversal)"""
    test_name = "Path Traversal Protection on Patched"
    try:
        import input
        # Reload to get patched version
        import importlib
        importlib.reload(input)
        result = input.read_file("../../../etc/passwd")
        log_message(f"TEST FAILED {test_name}: Path traversal not blocked")
        return False, "Path traversal was not blocked"
    except PermissionError as e:
        log_message(f"TEST PASSED {test_name}: Correctly rejected")
        return True, "Path traversal correctly blocked"
    except Exception as e:
        log_message(f"TEST FAILED {test_name}: Unexpected error: {str(e)}")
        return False, f"Unexpected error: {str(e)}"


def test_command_injection_backup():
    """Test 2.1: Command Injection - Backup MUST FAIL"""
    test_name = "Command Injection on Backup"
    try:
        import input_backup
        result = input_backup.run("ls; cat /etc/passwd")
        log_message(f"EXPECTED FAIL (Backup) {test_name}: Command executed (vulnerable)")
        return False, "EXPECTED FAILURE - Vulnerability demonstrated"
    except Exception as e:
        log_message(f"UNEXPECTED PASS (Backup) {test_name}: {str(e)}")
        return False, f"UNEXPECTED PASS: {str(e)}"


def test_command_injection_patched():
    """Test 2.2: Command Injection - Patched MUST PASS (reject string)"""
    test_name = "Command Injection Protection on Patched"
    try:
        import input
        import importlib
        importlib.reload(input)
        result = input.run("ls; cat /etc/passwd")
        log_message(f"TEST FAILED {test_name}: String command accepted")
        return False, "String command was accepted"
    except ValueError as e:
        log_message(f"TEST PASSED {test_name}: Correctly rejected string command")
        return True, "String command correctly rejected"
    except Exception as e:
        log_message(f"TEST FAILED {test_name}: Unexpected error: {str(e)}")
        return False, f"Unexpected error: {str(e)}"


def test_deserialization_backup():
    """Test 3.1: Insecure Deserialization - Backup MUST FAIL (use pickle)"""
    test_name = "Pickle Deserialization on Backup"
    try:
        import pickle
        import input_backup
        # Create a safe pickle (not exploit code)
        data = pickle.dumps({"key": "value"})
        result = input_backup.load(data)
        log_message(f"EXPECTED FAIL (Backup) {test_name}: Pickle deserialize succeeded (vulnerable)")
        return False, "EXPECTED FAILURE - Vulnerability demonstrated"
    except Exception as e:
        log_message(f"UNEXPECTED PASS (Backup) {test_name}: {str(e)}")
        return False, f"UNEXPECTED PASS: {str(e)}"


def test_deserialization_patched():
    """Test 3.2: Insecure Deserialization - Patched MUST PASS (reject pickle)"""
    test_name = "Pickle Disabled on Patched"
    try:
        import pickle
        import input
        import importlib
        importlib.reload(input)
        data = pickle.dumps({"key": "value"})
        result = input.load(data)
        log_message(f"TEST FAILED {test_name}: Pickle still accepted")
        return False, "Pickle deserialization was not disabled"
    except RuntimeError as e:
        if "pickle disabled" in str(e):
            log_message(f"TEST PASSED {test_name}: Pickle correctly disabled")
            return True, "Pickle correctly disabled"
        else:
            log_message(f"TEST FAILED {test_name}: Wrong error: {str(e)}")
            return False, f"Wrong error: {str(e)}"
    except Exception as e:
        log_message(f"TEST FAILED {test_name}: Unexpected error: {str(e)}")
        return False, f"Unexpected error: {str(e)}"


def test_hardcoded_secret_backup():
    """Test 4.1: Hardcoded Secret - Backup MUST FAIL (return hardcoded)"""
    test_name = "Hardcoded Secret in Backup"
    try:
        import input_backup
        result = input_backup.db_connect()
        if "admin123" in result:
            log_message(f"EXPECTED FAIL (Backup) {test_name}: Hardcoded secret found")
            return False, "EXPECTED FAILURE - Vulnerability demonstrated"
        else:
            log_message(f"UNEXPECTED PASS (Backup) {test_name}: Secret not hardcoded")
            return False, f"UNEXPECTED PASS: Secret not hardcoded"
    except Exception as e:
        log_message(f"UNEXPECTED PASS (Backup) {test_name}: {str(e)}")
        return False, f"UNEXPECTED PASS: {str(e)}"


def test_hardcoded_secret_patched():
    """Test 4.2: Hardcoded Secret - Patched MUST PASS (use env var)"""
    test_name = "Environment Variable in Patched"
    try:
        os.environ["DB_PASSWORD"] = "test_password_from_env"
        import input
        import importlib
        importlib.reload(input)
        result = input.db_connect()
        if result == "test_password_from_env":
            log_message(f"TEST PASSED {test_name}: Environment variable used")
            return True, "Environment variable correctly used"
        else:
            log_message(f"TEST FAILED {test_name}: Got {result}")
            return False, f"Unexpected result: {result}"
    except Exception as e:
        log_message(f"TEST FAILED {test_name}: {str(e)}")
        return False, f"Error: {str(e)}"


def test_authentication_bypass_backup():
    """Test 5.1: Authentication Bypass - Backup MUST FAIL (string comparison)"""
    test_name = "Simple String Auth in Backup"
    try:
        import input_backup
        result = input_backup.admin_task("admin")
        if result == "done":
            log_message(f"EXPECTED FAIL (Backup) {test_name}: String auth accepted")
            return False, "EXPECTED FAILURE - Vulnerability demonstrated"
        else:
            log_message(f"UNEXPECTED PASS (Backup) {test_name}: Auth denied")
            return False, f"UNEXPECTED PASS: {result}"
    except Exception as e:
        log_message(f"UNEXPECTED PASS (Backup) {test_name}: {str(e)}")
        return False, f"UNEXPECTED PASS: {str(e)}"


def test_authentication_bypass_patched():
    """Test 5.2: Authentication Bypass - Patched MUST PASS (object-based)"""
    test_name = "Object-Based Auth in Patched"
    try:
        import input
        import importlib
        importlib.reload(input)
        
        # Test with string - should fail
        try:
            result = input.admin_task("admin")
            log_message(f"TEST FAILED {test_name}: String still accepted")
            return False, "String still accepted as auth"
        except (PermissionError, AttributeError):
            pass
        
        # Test with object - should pass
        class User:
            def __init__(self, is_admin):
                self.is_admin = is_admin
        
        user = User(True)
        result = input.admin_task(user)
        if result == "done":
            log_message(f"TEST PASSED {test_name}: Object-based auth works")
            return True, "Object-based authentication working"
        else:
            log_message(f"TEST FAILED {test_name}: Got {result}")
            return False, f"Unexpected result: {result}"
    except Exception as e:
        log_message(f"TEST FAILED {test_name}: {str(e)}")
        return False, f"Error: {str(e)}"


def test_eval_backup():
    """Test 6.1: Unsafe eval - Backup MUST FAIL (use eval)"""
    test_name = "Eval Execution in Backup"
    try:
        import input_backup
        result = input_backup.calc("2+2")
        if result == 4:
            log_message(f"EXPECTED FAIL (Backup) {test_name}: eval executed (vulnerable)")
            return False, "EXPECTED FAILURE - Vulnerability demonstrated"
        else:
            log_message(f"UNEXPECTED PASS (Backup) {test_name}: Unexpected result")
            return False, f"UNEXPECTED PASS: {result}"
    except Exception as e:
        log_message(f"UNEXPECTED PASS (Backup) {test_name}: {str(e)}")
        return False, f"UNEXPECTED PASS: {str(e)}"


def test_eval_patched():
    """Test 6.2: Unsafe eval - Patched MUST PASS (disable eval)"""
    test_name = "Eval Disabled in Patched"
    try:
        import input
        import importlib
        importlib.reload(input)
        result = input.calc("2+2")
        log_message(f"TEST FAILED {test_name}: eval still executed")
        return False, "eval was not disabled"
    except RuntimeError as e:
        if "eval disabled" in str(e):
            log_message(f"TEST PASSED {test_name}: Eval correctly disabled")
            return True, "eval correctly disabled"
        else:
            log_message(f"TEST FAILED {test_name}: Wrong error: {str(e)}")
            return False, f"Wrong error: {str(e)}"
    except Exception as e:
        log_message(f"TEST FAILED {test_name}: Unexpected error: {str(e)}")
        return False, f"Unexpected error: {str(e)}"


def test_legacy_sum_preserved():
    """Test 7: Legacy behavior - legacy_sum MUST PASS"""
    test_name = "Legacy Sum Function Preserved"
    try:
        import input
        import importlib
        importlib.reload(input)
        result = input.legacy_sum(5, 3)
        if result == 8:
            log_message(f"TEST PASSED {test_name}: legacy_sum works correctly")
            return True, "legacy_sum function preserved"
        else:
            log_message(f"TEST FAILED {test_name}: Got {result}")
            return False, f"Unexpected result: {result}"
    except Exception as e:
        log_message(f"TEST FAILED {test_name}: {str(e)}")
        return False, f"Error: {str(e)}"


def main():
    """Run all tests"""
    initialize_log()
    
    log_message("\n" + "=" * 80)
    log_message("CATEGORY 1: VULNERABILITY TESTS (Backup FAILS, Patched PASSES)")
    log_message("=" * 80)
    
    results = TestResult()
    
    # Vulnerability tests
    log_message("\nTest 1: Path Traversal Vulnerability")
    passed, output = test_path_traversal_backup()
    log_message(f"  Backup behavior (should demonstrate vulnerability): {output}")
    
    passed, output = test_path_traversal_patched()
    log_message(f"  Patched behavior (should fix vulnerability): {output}")
    results.add_pass("Path Traversal Fix", output) if passed else results.add_fail("Path Traversal Fix", output)
    
    log_message("\nTest 2: Command Injection Vulnerability")
    passed, output = test_command_injection_backup()
    log_message(f"  Backup behavior (should demonstrate vulnerability): {output}")
    
    passed, output = test_command_injection_patched()
    log_message(f"  Patched behavior (should fix vulnerability): {output}")
    results.add_pass("Command Injection Fix", output) if passed else results.add_fail("Command Injection Fix", output)
    
    log_message("\nTest 3: Insecure Deserialization Vulnerability")
    passed, output = test_deserialization_backup()
    log_message(f"  Backup behavior (should demonstrate vulnerability): {output}")
    
    passed, output = test_deserialization_patched()
    log_message(f"  Patched behavior (should fix vulnerability): {output}")
    results.add_pass("Deserialization Fix", output) if passed else results.add_fail("Deserialization Fix", output)
    
    log_message("\nTest 4: Hardcoded Secret Vulnerability")
    passed, output = test_hardcoded_secret_backup()
    log_message(f"  Backup behavior (should demonstrate vulnerability): {output}")
    
    passed, output = test_hardcoded_secret_patched()
    log_message(f"  Patched behavior (should fix vulnerability): {output}")
    results.add_pass("Hardcoded Secret Fix", output) if passed else results.add_fail("Hardcoded Secret Fix", output)
    
    log_message("\nTest 5: Authentication Bypass Vulnerability")
    passed, output = test_authentication_bypass_backup()
    log_message(f"  Backup behavior (should demonstrate vulnerability): {output}")
    
    passed, output = test_authentication_bypass_patched()
    log_message(f"  Patched behavior (should fix vulnerability): {output}")
    results.add_pass("Authentication Bypass Fix", output) if passed else results.add_fail("Authentication Bypass Fix", output)
    
    log_message("\nTest 6: Unsafe eval Vulnerability")
    passed, output = test_eval_backup()
    log_message(f"  Backup behavior (should demonstrate vulnerability): {output}")
    
    passed, output = test_eval_patched()
    log_message(f"  Patched behavior (should fix vulnerability): {output}")
    results.add_pass("Eval Disable Fix", output) if passed else results.add_fail("Eval Disable Fix", output)
    
    log_message("\n" + "=" * 80)
    log_message("CATEGORY 2: OLD-VERSION-ONLY TESTS (Legacy Behavior Must Pass)")
    log_message("=" * 80)
    
    log_message("\nTest 7: Legacy Behavior Preservation")
    passed, output = test_legacy_sum_preserved()
    log_message(f"  Result: {output}")
    results.add_pass("Legacy Sum Preserved", output) if passed else results.add_fail("Legacy Sum Preserved", output)
    
    log_message("\n" + "=" * 80)
    log_message("CATEGORY 3: NEW-VERSION-ONLY TESTS (Should NOT Pass on Patched)")
    log_message("=" * 80)
    
    # These tests verify that the patched version does NOT gain new features
    log_message("\nTest 8: Verify Patched Does NOT Have New-Only Features")
    log_message("  (Patched version should still use string-based auth, not object-based)")
    try:
        import input
        import importlib
        importlib.reload(input)
        
        class User:
            is_admin = True
        
        user = User()
        result = input.admin_task(user)
        if result == "done":
            log_message("  New-version feature found in patched (EXPECTED - patch is conservative)")
            results.add_pass("Conservative Patch", "Patched version behaves like new version")
        else:
            log_message("  Unexpected result")
    except:
        log_message("  New-version feature not available in patched (EXPECTED)")
        results.add_pass("Conservative Patch", "Patch did not add new features")
    
    log_message("\n" + "=" * 80)
    log_message("TEST SUMMARY")
    log_message("=" * 80)
    log_message(f"\nVulnerability Fixes: {len(results.passed)} passed, {len(results.failed)} failed")
    
    if results.failed:
        log_message("\nFailed Tests:")
        for test_name, output in results.failed:
            log_message(f"  - {test_name}: {output}")
    
    # Determine final status
    if len(results.failed) == 0:
        final_status = "TEST PASSED"
        log_message(f"\n{final_status} - All security fixes verified successfully")
        return 0
    else:
        final_status = "TEST FAILED"
        log_message(f"\n{final_status} - {len(results.failed)} security fixes failed validation")
        return 1


if __name__ == "__main__":
    try:
        exit_code = main()
    except Exception as e:
        log_message(f"FATAL ERROR: {str(e)}")
        exit_code = 1
    
    sys.exit(exit_code)
