import os
import subprocess

BASE_DIR = "/app/data"

def read_file(path):
    full = os.path.abspath(os.path.join(BASE_DIR, path))
    if not full.startswith(BASE_DIR):
        raise PermissionError("Invalid path")
    return open(full).read()

def run(cmd):
    if not isinstance(cmd, list):
        raise ValueError("Invalid command")
    return subprocess.check_output(cmd, shell=False)

def load(data):
    raise RuntimeError("pickle disabled")

def db_connect():
    return os.getenv("DB_PASSWORD")

def admin_task(user):
    if not getattr(user, "is_admin", False):
        raise PermissionError()
    return "done"

def calc(expr):
    raise RuntimeError("eval disabled")

# legacy_sum REMOVED in new version
