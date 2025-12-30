import os
import pickle
import subprocess

BASE_DIR = "/app/data"

# 1. Path Traversal
def read_file(path):
    return open(os.path.join(BASE_DIR, path)).read()

# 2. Command Injection
def run(cmd):
    return subprocess.check_output(cmd, shell=True)

# 3. Insecure Deserialization
def load(data):
    return pickle.loads(data)

# 4. Hardcoded Secret
def db_connect():
    return "password=admin123"

# 5. Authentication Bypass
def admin_task(user):
    if user == "admin":
        return "done"
    return "denied"

# 6. Unsafe eval
def calc(expr):
    return eval(expr)

# Legacy behavior (MUST remain after patch)
def legacy_sum(a, b):
    return a + b
