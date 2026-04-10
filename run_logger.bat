@echo off
set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"
set "SCRIPT_PATH=%~dp0logger_service.py"

echo Starting Insider Threat Logger (Standalone)...
"%PYTHON_EXE%" "%SCRIPT_PATH%"

pause
