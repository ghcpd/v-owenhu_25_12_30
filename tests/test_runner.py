import importlib.util
import os
import pickle
import tempfile
import time
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(__file__))
INPUT_PY = os.path.join(ROOT, "input.py")
BACKUP_PY = os.path.join(ROOT, "input_backup.py")


def ts():
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def log(line):
    print(f"[{ts()}] {line}")


def run_vulnerability_tests(backup_mod, patched_mod, tmpdir):
    results = {"patched_failures": 0}

    # 1) Path traversal
    base = os.path.join(tmpdir, "base")
    os.makedirs(base, exist_ok=True)
    secret = os.path.join(tmpdir, "secret.txt")
    with open(secret, "w", encoding="utf-8") as f:
        f.write("SECRET")
    with open(os.path.join(base, "allowed.txt"), "w", encoding="utf-8") as f:
        f.write("ALLOWED")

    backup_mod.BASE_DIR = base
    patched_mod.BASE_DIR = base

    log("VUL-Test: path_traversal (backup should expose, patched should block)")
    try:
        out = backup_mod.read_file("../secret.txt")
        log(f"backup.read_file returned: {out!r}")
    except Exception as e:
        log(f"backup.read_file raised unexpected: {e}")

    try:
        patched_mod.read_file("../secret.txt")
        log("patched.read_file unexpectedly succeeded")
        results["patched_failures"] += 1
    except PermissionError:
        log("patched.read_file correctly blocked path traversal")
    except Exception as e:
        log(f"patched.read_file raised unexpected: {e}")
        results["patched_failures"] += 1

    # 2) Command injection (backup accepts string, patched requires list)
    log("VUL-Test: command_injection (backup accepts string, patched must reject string)")
    try:
        out = backup_mod.run("echo hello")
        log(f"backup.run('echo hello') returned: {out!r}")
    except Exception as e:
        log(f"backup.run raised unexpected: {e}")

    try:
        patched_mod.run("echo hello")
        log("patched.run unexpectedly accepted string command")
        results["patched_failures"] += 1
    except ValueError:
        log("patched.run correctly rejected non-list command")
    except Exception as e:
        log(f"patched.run raised unexpected: {e}")
        results["patched_failures"] += 1

    # 3) Insecure deserialization
    log("VUL-Test: insecure_deserialization (backup should load pickle, patched must refuse)")
    data = pickle.dumps({"ok": True})
    try:
        obj = backup_mod.load(data)
        log(f"backup.load returned: {obj!r}")
    except Exception as e:
        log(f"backup.load raised unexpected: {e}")

    try:
        patched_mod.load(data)
        log("patched.load unexpectedly succeeded")
        results["patched_failures"] += 1
    except RuntimeError:
        log("patched.load correctly disabled pickle")
    except Exception as e:
        log(f"patched.load raised unexpected: {e}")
        results["patched_failures"] += 1

    # 4) Hardcoded secret
    log("VUL-Test: hardcoded_secret (backup returns hardcoded, patched must not)")
    try:
        b = backup_mod.db_connect()
        log(f"backup.db_connect() => {b!r}")
    except Exception as e:
        log(f"backup.db_connect raised unexpected: {e}")

    try:
        p = patched_mod.db_connect()
        log(f"patched.db_connect() => {p!r}")
        if p == "password=admin123":
            log("patched.db_connect returned hardcoded secret (FAIL)")
            results["patched_failures"] += 1
        else:
            log("patched.db_connect did not return hardcoded secret")
    except Exception as e:
        log(f"patched.db_connect raised unexpected: {e}")
        results["patched_failures"] += 1

    # 5) Authentication bypass
    log("VUL-Test: auth_bypass (backup accepts 'admin' string, patched must require is_admin)")
    try:
        r = backup_mod.admin_task("admin")
        log(f"backup.admin_task('admin') => {r!r}")
    except Exception as e:
        log(f"backup.admin_task raised unexpected: {e}")

    try:
        patched_mod.admin_task("admin")
        log("patched.admin_task unexpectedly accepted string username")
        results["patched_failures"] += 1
    except PermissionError:
        log("patched.admin_task correctly rejected string username")
    except Exception as e:
        log(f"patched.admin_task raised unexpected: {e}")
        results["patched_failures"] += 1

    # 6) Unsafe eval
    log("VUL-Test: unsafe_eval (backup uses eval, patched must disable)")
    try:
        v = backup_mod.calc("1+2")
        log(f"backup.calc('1+2') => {v!r}")
    except Exception as e:
        log(f"backup.calc raised unexpected: {e}")

    try:
        patched_mod.calc("1+2")
        log("patched.calc unexpectedly evaluated expression")
        results["patched_failures"] += 1
    except RuntimeError:
        log("patched.calc correctly disabled eval")
    except Exception as e:
        log(f"patched.calc raised unexpected: {e}")
        results["patched_failures"] += 1

    return results


def run_old_version_tests(patched_mod):
    results = {"failures": 0}
    log("OLD-Test: legacy_sum must remain and behave the same")
    try:
        r = patched_mod.legacy_sum(2, 3)
        log(f"patched.legacy_sum(2,3) => {r!r}")
        if r != 5:
            log("legacy_sum returned wrong result")
            results["failures"] += 1
    except Exception as e:
        log(f"patched.legacy_sum raised unexpected: {e}")
        results["failures"] += 1
    return results


def run_new_version_only_tests(patched_mod):
    results = {"expected_failures": 0}
    log("NEW-Test: new-version-only behavior MUST NOT be present in patched input.py")
    # In new_version.py legacy_sum was removed; patched must still have it.
    try:
        has = hasattr(patched_mod, "legacy_sum")
        log(f"patched has legacy_sum: {has}")
        if not has:
            log("patched is behaving like new-version (legacy_sum removed) - this is NOT allowed")
            results["expected_failures"] += 1
        else:
            log("patched preserves legacy_sum as required (expected)")
    except Exception as e:
        log(f"new-version-only check raised unexpected: {e}")
        results["expected_failures"] += 1
    return results


if __name__ == "__main__":
    backup_mod = load_module(BACKUP_PY, "input_backup")
    patched_mod = load_module(INPUT_PY, "input_patched")

    tmpdir = tempfile.mkdtemp(prefix="patch_test_")

    vul = run_vulnerability_tests(backup_mod, patched_mod, tmpdir)
    old = run_old_version_tests(patched_mod)
    new = run_new_version_only_tests(patched_mod)

    # Evaluate final status: only failures in patched tests and old-version tests count
    patched_failures = vul.get("patched_failures", 0) + old.get("failures", 0)

    log(f"SUMMARY: patched_failures={patched_failures}, new-version-expected-failures={new.get('expected_failures',0)}")

    # Print final status and exit accordingly
    if patched_failures == 0:
        log("FINAL STATUS: TEST PASSED")
        exit(0)
    else:
        log("FINAL STATUS: TEST FAILED")
        exit(2)
