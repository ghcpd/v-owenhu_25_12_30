@echo off
REM Test runner for Windows

setlocal enabledelayedexpansion

set DB_PASSWORD=test_password_from_env

if not exist logs (
    mkdir logs
)

cd /d "%~dp0"

python auto_test.py

endlocal
