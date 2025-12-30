@echo off
REM Run automated tests on Windows
python -u auto_test.py
if %ERRORLEVEL% neq 0 exit /b %ERRORLEVEL%
