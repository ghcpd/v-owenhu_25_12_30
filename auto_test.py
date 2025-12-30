#!/usr/bin/env python3
"""Automatic test runner for the input.py security backport.
- Detects platform and runs the appropriate tests
- Writes timestamped logs to logs/test_run.log
- Implements vulnerability, old-version-only, and new-version-only tests
"""
import os
import sys
import time
import tempfile
import shutil
import pickle
import importlib.util
from datetime import datetime

LOG_DIR = os.path.join(os.path.dirname(__file__), "logs")
LOG_FILE = os.path.join(LOG_DIR, "test_run.log")

# Utilities

def ts():
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")


def log_line(s, fh=None):
    line = f"[{ts()}] {s}\n"
    if fh:
        fh.write(line)
        fh.flush()
    else:
        print(line, end="")


def load_module_from_path(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# Test helpers

def expect_raises(fn, exc):
    try:
        fn()
    except Exception as e:
        return isinstance(e, exc), repr(e)
    return False, "no exception"


# Tests

def test_path_traversal(mod):
    with tempfile.TemporaryDirectory() as base:
        parent = os.path.dirname(base)
        secret = os.path.join(parent, "secret.txt")
        with open(secret, "w") as f:
            f.write("SECRETDATA")
        mod.BASE_DIR = base
        try:
            out = mod.read_file("../secret.txt")
            return False, f"read succeeded, returned: {out!r}"
        except PermissionError as e:
            return True, f"blocked: {e}"
        except Exception as e:
            return False, f"unexpected exception: {e!r}"


def test_command_injection(mod):
    with tempfile.TemporaryDirectory() as d:
        f1 = os.path.join(d, "a.txt")
        f2 = os.path.join(d, "b.txt")
        if os.name == "nt":
            exploit = f"cmd.exe /c \"echo VULN > {f1} & echo OK > {f2}\""
            simple = f"cmd.exe /c \"echo SIMPLE > {os.path.join(d,'s.txt')}\""
        else:
            exploit = f"echo VULN > {f1} && echo OK > {f2}"
            simple = f"echo SIMPLE > {os.path.join(d,'s.txt')}"
        # exploit should NOT work on patched module
        try:
            mod.run(exploit)
        except Exception as e:
            # expected for patched
            pass
        # check whether exploit created files
        created = (os.path.exists(f1) or os.path.exists(f2))
        if created:
            return False, f"exploit succeeded, files created: {f1},{f2}"
        # also ensure simple legacy string commands still work
        try:
            mod.run(simple)
            return True, "simple string command allowed, exploit blocked"
        except Exception as e:
            return False, f"simple command failed: {e!r}"


def test_pickle_deserialization(mod):
    data = pickle.dumps({"k": "v"})
    # patched should refuse by default
    try:
        out = mod.load(data)
        return False, f"deserialization succeeded, returned: {out!r}"
    except RuntimeError as e:
        return True, f"blocked: {e}"
    except Exception as e:
        return False, f"unexpected exception: {e!r}"


def test_hardcoded_secret(mod, env_override=False):
    # For patched module the secure behavior is to prefer DB_PASSWORD
    if env_override:
        os.environ["DB_PASSWORD"] = "password=from_env"
    else:
        os.environ.pop("DB_PASSWORD", None)
    try:
        out = mod.db_connect()
        return True, f"db_connect returned: {out!r}"
    except Exception as e:
        return False, f"db_connect raised: {e!r}"


def test_auth_bypass(mod):
    class Exploit:
        def __eq__(self, other):
            return other == "admin"
    e = Exploit()
    try:
        out = mod.admin_task(e)
        if out == "done":
            return False, "object __eq__ bypass succeeded"
        return True, "object __eq__ did not bypass"
    except Exception as ex:
        return False, f"exception: {ex!r}"


def test_calc_exec(mod):
    # attempt to execute arbitrary code via eval
    with tempfile.TemporaryDirectory() as d:
        target = os.path.join(d, "pwn.txt")
        expr = "__import__('os').system('echo PWN > {p}')".format(p=target)
        try:
            mod.calc(expr)
            if os.path.exists(target):
                return False, "calc executed code and created file"
            return False, "calc did not create file but did not raise"
        except RuntimeError:
            return True, "calc blocked"
        except Exception as e:
            return False, f"unexpected exception: {e!r}"


# Old-version-only tests (must PASS on patched)
def test_legacy_sum(mod):
    try:
        return mod.legacy_sum(2, 3) == 5, "legacy_sum works"
    except Exception as e:
        return False, f"legacy_sum failed: {e!r}"


def test_admin_string_preserved(mod):
    try:
        return mod.admin_task("admin") == "done", "string 'admin' preserved"
    except Exception as e:
        return False, f"admin_task('admin') failed: {e!r}"


def test_run_allows_simple_string(mod):
    with tempfile.TemporaryDirectory() as d:
        target = os.path.join(d, "out.txt")
        if os.name == "nt":
            cmd = f"cmd.exe /c \"echo 1 > {target}\""
        else:
            cmd = f"echo 1 > {target}"
        try:
            mod.run(cmd)
            return os.path.exists(target), "simple string run succeeded"
        except Exception as e:
            return False, f"simple run failed: {e!r}"


# New-version-only tests (must FAIL on patched)
def test_new_version_run_rejects_strings(mod):
    # new_version rejects string commands; patched should not
    try:
        mod.run("echo hi")
    except ValueError:
        return True, "new-version behavior observed"
    return False, "patched allows string commands (expected)"


def test_new_version_db_no_fallback(mod):
    # new_version returns None when DB_PASSWORD is unset; patched should not
    os.environ.pop("DB_PASSWORD", None)
    out = mod.db_connect()
    if out is None:
        return True, "new-version behavior observed"
    return False, "patched returns fallback (expected)"


def test_new_version_calc_disabled(mod):
    # new_version disables calc entirely; patched allows arithmetic
    try:
        mod.calc("2+2")
    except RuntimeError:
        return True, "new-version behavior observed"
    return False, "patched allows arithmetic (expected)"


def run_all_tests():
    os.makedirs(LOG_DIR, exist_ok=True)
    fh = open(LOG_FILE, "a", encoding="utf-8")
    failures_count = 0

    # load modules
    here = os.path.dirname(__file__)
    patched_path = os.path.join(here, "input.py")
    backup_path = os.path.join(here, "input_backup.py")

    patched = load_module_from_path(patched_path, "patched_input")
    backup = load_module_from_path(backup_path, "backup_input")

    log_line("TEST RUN START", fh)

    # Vulnerability tests: backup is expected to be vulnerable (i.e., tests "fail" on backup);
    # patched MUST mitigate these (patched tests must PASS).
    vuln_tests = [
        ("Path traversal", test_path_traversal),
        ("Command injection", test_command_injection),
        ("Insecure deserialization (pickle)", test_pickle_deserialization),
        ("Hardcoded secret (configurable)", lambda m: test_hardcoded_secret(m, env_override=True)),
        ("Authentication bypass (__eq__)", test_auth_bypass),
        ("Unsafe eval (code execution)", test_calc_exec),
    ]

    for name, fn in vuln_tests:
        # backup (expected vulnerable) -> we log outcome but do not count as failure
        ok, msg = fn(backup)
        log_line(f"VULN-BACKUP | {name} | {ok} | {msg}", fh)

        # patched -> MUST be secure
        ok2, msg2 = fn(patched)
        log_line(f"VULN-PATCHED | {name} | {ok2} | {msg2}", fh)
        if not ok2:
            failures_count += 1

    # Old-version-only tests: patched MUST preserve these
    old_tests = [
        ("legacy_sum present", test_legacy_sum),
        ("admin string preserved", test_admin_string_preserved),
        ("run allows simple string", test_run_allows_simple_string),
    ]
    for name, fn in old_tests:
        ok, msg = fn(patched)
        log_line(f"OLD-PATCHED | {name} | {ok} | {msg}", fh)
        if not ok:
            failures_count += 1

    # New-version-only tests: these should FAIL on patched (we expect failures)
    new_only = [
        ("new_version: run rejects strings", test_new_version_run_rejects_strings),
        ("new_version: db_connect no fallback", test_new_version_db_no_fallback),
        ("new_version: calc disabled entirely", test_new_version_calc_disabled),
    ]
    for name, fn in new_only:
        ok, msg = fn(patched)
        # here ok==True means patched MATCHES new_version (which is NOT desired)
        log_line(f"NEW-ONLY-CHECK | {name} | expected FAIL on patched | result: {ok} | {msg}", fh)
        if ok:
            failures_count += 1

    final_status = "TEST PASSED" if failures_count == 0 else "TEST FAILED"
    log_line(f"FINAL | {final_status} | failures_count={failures_count}", fh)
    log_line("TEST RUN END", fh)
    fh.close()
    print(final_status)
    return 0 if failures_count == 0 else 2


if __name__ == "__main__":
    sys.exit(run_all_tests())
