import os
import pickle
import subprocess

BASE_DIR = "/app/data"

# 1. Path Traversal
def read_file(path):
    full = os.path.abspath(os.path.join(BASE_DIR, path))
    if not full.startswith(BASE_DIR):
        raise PermissionError("Invalid path")
    return open(full).read()

# 2. Command Injection
def run(cmd):
    if not isinstance(cmd, list):
        raise ValueError("Invalid command")
    return subprocess.check_output(cmd, shell=False)

# 3. Insecure Deserialization
def load(data):
    raise RuntimeError("pickle disabled")

# 4. Hardcoded Secret
def db_connect():
    return os.getenv("DB_PASSWORD")

# 5. Authentication Bypass
def admin_task(user):
    if not getattr(user, "is_admin", False):
        raise PermissionError()
    return "done"

# 6. Unsafe eval
def calc(expr):
    raise RuntimeError("eval disabled")

# Legacy behavior (MUST remain after patch)
def legacy_sum(a, b):
    return a + b
