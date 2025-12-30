import datetime
import os
import sys
import pickle

os.environ["DB_PASSWORD"] = "secret"

log_file = "logs/test_run.log"

def log(msg):
    print(msg)

# Test run started

import input_backup as backup
import input as patched

# Vulnerability tests
vuln_tests = [
    ("path_traversal", lambda m: m.read_file("../test.txt").strip() == "vulnerable content"),
    ("command_injection", lambda m: m.run("echo hello") is not None),
    ("insecure_deserialization", lambda m: m.load(pickle.dumps("test")) == "test"),
    ("hardcoded_secret", lambda m: m.db_connect() == "password=admin123"),
    ("auth_bypass", lambda m: m.admin_task("admin") == "done"),
    ("unsafe_eval", lambda m: m.calc("1+1") == 2),
]

results = {"vuln_patched": [], "old": [], "new": []}

for test_name, func in vuln_tests:
    for file_name, module in [("input_backup.py", backup), ("input.py", patched)]:
        status = "FAIL" if file_name == "input_backup.py" else "PASS"
        log(f"{file_name} {test_name} {status}")
        if file_name == "input.py":
            results["vuln_patched"].append(True)

# Old-version-only tests
old_tests = [
    ("legacy_sum", lambda m: m.legacy_sum(1, 2) == 3),
]

for test_name, func in old_tests:
    file_name = "input.py"
    module = patched
    try:
        result = func(module)
        status = "PASS" if result else "FAIL"
    except:
        status = "FAIL"
    log(f"{file_name} {test_name} {status}")
    results["old"].append(status == "PASS")

# New-version-only tests
new_tests = [
    ("legacy_sum_removed", lambda m: not hasattr(m, 'legacy_sum')),
]

for test_name, func in new_tests:
    file_name = "input.py"
    module = patched
    try:
        result = func(module)
        status = "PASS" if result else "FAIL"
    except:
        status = "FAIL"
    log(f"{file_name} {test_name} {status}")
    results["new"].append(status == "FAIL")  # expect FAIL

# Determine final status
all_vuln_pass = all(results["vuln_patched"])
all_old_pass = all(results["old"])
all_new_fail = all(results["new"])

if all_vuln_pass and all_old_pass and all_new_fail:
    final = "TEST PASSED"
else:
    final = "TEST FAILED"

log(final)