@echo off
python -u tests\run_tests.py
IF %ERRORLEVEL% NEQ 0 EXIT /B %ERRORLEVEL%
