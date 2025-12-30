import os
import pickle
import subprocess

BASE_DIR = "/app/data"

# 1. Path Traversal
def read_file(path):
    # resolve and ensure the requested file is inside BASE_DIR
    full = os.path.abspath(os.path.join(BASE_DIR, path))
    base = os.path.abspath(BASE_DIR)
    if not (full == base or full.startswith(base + os.sep)):
        raise PermissionError("Invalid path")
    return open(full).read()

# 2. Command Injection
def run(cmd):
    # allow simple legacy string commands but block shell-control operators
    # allow redirection (>, <) for backward compatibility but forbid separators/pipes
    if isinstance(cmd, str):
        forbidden_subs = ("&&", "||", ";", "`", "$(", "|", "&")
        if any(sub in cmd for sub in forbidden_subs):
            raise ValueError("unsafe command")
        return subprocess.check_output(cmd, shell=True)
    if isinstance(cmd, (list, tuple)):
        return subprocess.check_output(cmd, shell=False)
    raise ValueError("Invalid command")

# 3. Insecure Deserialization
def load(data):
    # disabled by default; opt-in with ENABLE_PICKLE=1 for legacy compatibility
    if os.getenv("ENABLE_PICKLE") == "1":
        return pickle.loads(data)
    raise RuntimeError("pickle disabled")

# 4. Hardcoded Secret
def db_connect():
    # prefer environment-configured secret; fall back to legacy value for backward compatibility
    val = os.getenv("DB_PASSWORD")
    if val is not None:
        return val
    return "password=admin123"

# 5. Authentication Bypass
def admin_task(user):
    # only treat the literal string 'admin' as admin (avoid __eq__ attack),
    # but also accept user objects that explicitly declare is_admin
    if isinstance(user, str) and user == "admin":
        return "done"
    if getattr(user, "is_admin", False):
        return "done"
    return "denied"

# 6. Unsafe eval
def calc(expr):
    # allow only safe arithmetic expressions (no names/calls)
    import ast

    try:
        node = ast.parse(expr, mode="eval")
    except SyntaxError:
        raise RuntimeError("eval disabled")

    for n in ast.walk(node):
        if not isinstance(n, (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant,
                              ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Mod, ast.Pow,
                              ast.UAdd, ast.USub, ast.Load, ast.Tuple, ast.List, ast.Expr)):
            raise RuntimeError("eval disabled")
    return eval(compile(node, "<calc>", "eval"), {"__builtins__": {}}, {})

# Legacy behavior (MUST remain after patch)
def legacy_sum(a, b):
    return a + b
