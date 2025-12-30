import os
import platform
import subprocess
import sys
from datetime import datetime

LOG_DIR = os.path.join(os.path.dirname(__file__), "logs")
LOG_FILE = os.path.join(LOG_DIR, "test_run.log")

os.makedirs(LOG_DIR, exist_ok=True)

def timestamp():
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

def run_cmd(cmd):
    proc = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return proc.returncode, proc.stdout + proc.stderr

if __name__ == "__main__":
    system = platform.system()
    if system == "Windows":
        cmd = ["cmd", "/c", "run_test.bat"]
    else:
        cmd = ["/bin/bash", "run_test.sh"]

    rc, out = run_cmd(cmd)

    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{timestamp()}] Running tests on {system}\n")
        f.write(out + "\n")
        final = "TEST PASSED" if rc == 0 else "TEST FAILED"
        f.write(f"[{timestamp()}] {final}\n")

    print(out)
    print(final)
    sys.exit(rc)
