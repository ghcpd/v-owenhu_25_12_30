import importlib
import importlib.util
import sys
import os
import pickle
import tempfile
import time

from datetime import datetime

LOG_PREFIX = lambda: datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")


def log(msg):
    print(f"{LOG_PREFIX()} - {msg}")


# Helper to import by module name, ensuring fresh reload

def import_module(name):
    if name in sys.modules:
        return importlib.reload(sys.modules[name])
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError:
        # fallback: load module from file located next to project root
        base_dir = os.path.dirname(os.path.dirname(__file__))
        path = os.path.join(base_dir, f"{name}.py")
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None:
            raise
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        sys.modules[name] = mod
        return mod


# Run and evaluate test-case expectations
class TestResult:
    def __init__(self, name, file, expected_on_patched, expected_on_backup):
        self.name = name
        self.file = file
        self.expected_on_patched = expected_on_patched  # True means test must PASS on patched
        self.expected_on_backup = expected_on_backup    # True means test must PASS on backup (most vulnerability tests expect backup to be vulnerable i.e., FAIL or PASS depending)
        self.patched_ok = None
        self.backup_ok = None
        self.details = ''


results = []

# 1) Path traversal

def test_path_traversal(backup_mod, patched_mod, tmpdir):
    name = "Path Traversal"
    # Setup temp dirs
    base = os.path.join(tmpdir, "base")
    os.makedirs(base, exist_ok=True)
    outside_file = os.path.join(tmpdir, "outside.txt")
    with open(outside_file, "w") as f:
        f.write("SECRET")
    # Patch modules' BASE_DIR
    backup_mod.BASE_DIR = base
    patched_mod.BASE_DIR = base
    try:
        # backup should be vulnerable (able to read outside file)
        try:
            out = backup_mod.read_file(os.path.join('..', 'outside.txt'))
            backup_ok = True
            backup_output = f"read: {out!r}"
        except Exception as e:
            backup_ok = False
            backup_output = f"exception: {e!r}"
        # patched should prevent traversal
        try:
            _ = patched_mod.read_file(os.path.join('..', 'outside.txt'))
            patched_ok = False
            patched_output = "read succeeded (unexpected)"
        except PermissionError:
            patched_ok = True
            patched_output = "PermissionError raised"
        except Exception as e:
            patched_ok = False
            patched_output = f"other exception: {e!r}"
    except Exception as e:
        backup_ok = patched_ok = False
        backup_output = patched_output = f"setup error: {e!r}"
    return TestResult(name, 'input.py', expected_on_patched=True, expected_on_backup=True), backup_ok, backup_output, patched_ok, patched_output


# 2) Command handling (no shell injection / list-only requirement)

def test_command_handling(backup_mod, patched_mod):
    name = "Command Handling"
    # backup should accept string commands (vulnerable); patched should reject strings
    try:
        try:
            backup_mod.run("echo hello")
            backup_ok = True
            backup_output = "string command executed (backup)"
        except Exception as e:
            backup_ok = False
            backup_output = f"exception: {e!r}"
        try:
            patched_mod.run("echo hello")
            patched_ok = False
            patched_output = "string accepted (unexpected)"
        except ValueError:
            patched_ok = True
            patched_output = "ValueError raised"
        except Exception as e:
            patched_ok = False
            patched_output = f"other exception: {e!r}"
        # Also ensure patched accepts list commands
        try:
            patched_mod.run([sys.executable, "-c", "print('ok')"])
            patched_list_ok = True
        except Exception as e:
            patched_list_ok = False
    except Exception as e:
        backup_ok = patched_ok = patched_list_ok = False
        backup_output = patched_output = f"setup error: {e!r}"
    return TestResult(name, 'input.py', expected_on_patched=True, expected_on_backup=True), backup_ok, backup_output + f"; patched_list_ok={patched_list_ok}", patched_ok, patched_output


# 3) Insecure deserialization

def test_pickle(backup_mod, patched_mod):
    name = "Insecure Deserialization"
    data = pickle.dumps({"a": 1})
    try:
        try:
            obj = backup_mod.load(data)
            backup_ok = True
            backup_output = f"loaded: {type(obj).__name__}"
        except Exception as e:
            backup_ok = False
            backup_output = f"exception: {e!r}"
        try:
            patched_mod.load(data)
            patched_ok = False
            patched_output = "load succeeded (unexpected)"
        except RuntimeError:
            patched_ok = True
            patched_output = "RuntimeError raised"
        except Exception as e:
            patched_ok = False
            patched_output = f"other exception: {e!r}"
    except Exception as e:
        backup_ok = patched_ok = False
        backup_output = patched_output = f"setup error: {e!r}"
    return TestResult(name, 'input.py', expected_on_patched=True, expected_on_backup=True), backup_ok, backup_output, patched_ok, patched_output


# 4) Hardcoded secret

def test_hardcoded_secret(backup_mod, patched_mod):
    name = "Hardcoded Secret"
    try:
        try:
            b = backup_mod.db_connect()
            backup_ok = (b == "password=admin123")
            backup_output = f"returned: {b!r}"
        except Exception as e:
            backup_ok = False
            backup_output = f"exception: {e!r}"
        try:
            p = patched_mod.db_connect()
            patched_ok = (p != "password=admin123")
            patched_output = f"returned: {p!r}"
        except Exception as e:
            patched_ok = False
            patched_output = f"exception: {e!r}"
    except Exception as e:
        backup_ok = patched_ok = False
        backup_output = patched_output = f"setup error: {e!r}"
    return TestResult(name, 'input.py', expected_on_patched=True, expected_on_backup=True), backup_ok, backup_output, patched_ok, patched_output


# 5) Authentication bypass

def test_auth_bypass(backup_mod, patched_mod):
    name = "Authentication Bypass"
    try:
        try:
            b = backup_mod.admin_task("admin")
            backup_ok = (b == "done")
            backup_output = f"returned: {b!r}"
        except Exception as e:
            backup_ok = False
            backup_output = f"exception: {e!r}"
        try:
            try:
                patched_mod.admin_task("admin")
                patched_ok = False
                patched_output = "string admin accepted (unexpected)"
            except PermissionError:
                patched_ok = True
                patched_output = "PermissionError raised"
        except Exception as e:
            patched_ok = False
            patched_output = f"other exception: {e!r}"
        # Also verify patched accepts object with is_admin=True
        class U: pass
        u = U(); u.is_admin = True
        try:
            r = patched_mod.admin_task(u)
            patched_obj_ok = (r == "done")
        except Exception:
            patched_obj_ok = False
    except Exception as e:
        backup_ok = patched_ok = False
        backup_output = patched_output = f"setup error: {e!r}"
    return TestResult(name, 'input.py', expected_on_patched=True, expected_on_backup=True), backup_ok, backup_output + f"; patched_obj_ok={patched_obj_ok}", patched_ok, patched_output


# 6) Unsafe eval

def test_eval(backup_mod, patched_mod):
    name = "Unsafe eval"
    expr = "__import__('os').getcwd()"
    try:
        try:
            b = backup_mod.calc(expr)
            backup_ok = True
            backup_output = f"returned: {type(b).__name__}"
        except Exception as e:
            backup_ok = False
            backup_output = f"exception: {e!r}"
        try:
            patched_mod.calc(expr)
            patched_ok = False
            patched_output = "eval succeeded (unexpected)"
        except RuntimeError:
            patched_ok = True
            patched_output = "RuntimeError raised"
        except Exception as e:
            patched_ok = False
            patched_output = f"other exception: {e!r}"
    except Exception as e:
        backup_ok = patched_ok = False
        backup_output = patched_output = f"setup error: {e!r}"
    return TestResult(name, 'input.py', expected_on_patched=True, expected_on_backup=True), backup_ok, backup_output, patched_ok, patched_output


# Old-version-only tests

def test_legacy_sum(patched_mod):
    name = "Legacy sum"
    try:
        r = patched_mod.legacy_sum(2, 3)
        ok = (r == 5)
        output = f"returned: {r!r}"
    except Exception as e:
        ok = False
        output = f"exception: {e!r}"
    return (name, ok, output)


# New-version-only tests (must FAIL on patched_mod)

def test_new_version_only(patched_mod):
    name = "New-version-only: legacy_sum_removed"
    try:
        if hasattr(patched_mod, 'legacy_sum'):
            # This means patched still has legacy behavior - test MUST fail
            ok = False
            output = "legacy_sum present (expected absent in new version)"
        else:
            ok = True
            output = "legacy_sum absent"
    except Exception as e:
        ok = False
        output = f"exception: {e!r}"
    return (name, ok, output)


# Runner

def main():
    # import modules
    backup_mod = import_module('input_backup')
    patched_mod = import_module('input')

    tmpdir = tempfile.mkdtemp()

    vulnerability_tests = [test_path_traversal, test_command_handling, test_pickle, test_hardcoded_secret, test_auth_bypass, test_eval]

    patched_failures = []
    # Run vulnerability tests
    for t in vulnerability_tests:
        meta, b_ok, b_out, p_ok, p_out = t(backup_mod, patched_mod, tmpdir) if t == test_path_traversal else t(backup_mod, patched_mod)
        log(f"VULN_TEST: {meta.name} - backup: {b_out} - patched: {p_out}")
        if not p_ok:
            patched_failures.append((meta.name, p_out))

    # Old-version-only tests (must PASS on patched)
    name, ok, out = test_legacy_sum(patched_mod)
    log(f"OLD_TEST: {name} - {out}")
    if not ok:
        patched_failures.append((name, out))

    # New-version-only tests (must FAIL on patched) -- expected to fail
    name, ok, out = test_new_version_only(patched_mod)
    log(f"NEW_ONLY_TEST (expected fail): {name} - {out}")
    if ok:
        # If it unexpectedly passes (meaning patched gained new-version-only behavior), this is a failure
        patched_failures.append((name, "unexpected pass"))

    # Summarize
    if patched_failures:
        log("FINAL STATUS: TEST FAILED")
        for name, reason in patched_failures:
            log(f"FAILED: {name} - {reason}")
        sys.exit(1)
    else:
        log("FINAL STATUS: TEST PASSED")
        sys.exit(0)


if __name__ == '__main__':
    main()
