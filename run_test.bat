@echo off
python -u tests\test_runner.py
if %ERRORLEVEL% NEQ 0 (
  exit /b %ERRORLEVEL%
)
