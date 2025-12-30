import os
import sys
import subprocess
from datetime import datetime

LOG_DIR = os.path.join(os.path.dirname(__file__), 'logs')
LOG_FILE = os.path.join(LOG_DIR, 'test_run.log')

if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)


def timestamp():
    return datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')


def run_script(cmd, shell=False):
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, shell=shell)
    return proc.returncode, proc.stdout.decode('utf-8', errors='replace')


def main():
    # Detect platform
    is_windows = (os.name == 'nt')
    if is_windows:
        script = ['run_test.bat']
    else:
        script = ['./run_test.sh']

    start = timestamp()
    header = f"{start} - AUTO_TEST START - running: {' '.join(script)}\n"

    code, out = run_script(script, shell=(is_windows))

    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(header)
        f.write(out)
        final_status = 'TEST PASSED' if code == 0 else 'TEST FAILED'
        f.write(f"{timestamp()} - {final_status}\n")

    print(out)
    print(f"{timestamp()} - {final_status}")
    sys.exit(code)


if __name__ == '__main__':
    main()
