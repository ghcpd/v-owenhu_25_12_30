import platform
import subprocess
import os

# Detect environment
system = platform.system()
if system == "Windows":
    script = "run_test.bat"
else:
    # Linux, macOS, Docker
    script = "run_test.sh"

# Run the script
result = subprocess.run([script], capture_output=True, text=True, cwd=os.getcwd())

# Save output to log
with open("logs/test_run.log", "w") as f:
    f.write(result.stdout)
    if result.stderr:
        f.write("STDERR: " + result.stderr)