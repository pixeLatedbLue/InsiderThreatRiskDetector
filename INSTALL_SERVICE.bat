@echo off
setlocal
cd /d "%~dp0"

echo ========================================================
echo   Insider Threat Logger - Service Installer (Python Native)
echo ========================================================

:: 1. Check for Admin privileges
openfiles >nul 2>&1
if %errorlevel% NEQ 0 (
    echo [ERROR] This script requires Administrator privileges.
    echo         Please right-click and select "Run as administrator".
    pause
    exit /b 1
)

:: 2. Configure Paths
set "SERVICE_NAME=InsiderThreatLogger"
set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"
set "SCRIPT_PATH=%~dp0logger_service.py"

:: 3. Stop/Remove existing service (pywin32 style)
echo [INFO] Cleaning up existing service...
"%PYTHON_EXE%" "%SCRIPT_PATH%" stop >nul 2>&1
"%PYTHON_EXE%" "%SCRIPT_PATH%" remove >nul 2>&1

:: Also try NSSM cleanup just in case
nssm stop %SERVICE_NAME% >nul 2>&1
nssm remove %SERVICE_NAME% confirm >nul 2>&1
sc stop %SERVICE_NAME% >nul 2>&1
sc delete %SERVICE_NAME% >nul 2>&1
timeout /t 5 /nobreak >nul

:: 4. Install Service (pywin32 style)
echo [INFO] Installing service %SERVICE_NAME%...
"%PYTHON_EXE%" "%SCRIPT_PATH%" --startup=auto install
if %errorlevel% NEQ 0 (
    echo [ERROR] Failed to install service. 
    echo         Ensure you are running as Admin.
    pause
    exit /b 1
)

:: 5. Set Log On User (Instructional)
echo [WARN] IMPORTANT: You MUST set the Log On user manually for file access to work.
echo ----------------------------------------------------
echo 1. Open Services (Win+R -> services.msc)
echo 2. Find "Insider Threat Logger Service"
echo 3. Right-Click -> Properties -> Log On
echo 4. Select "This account" and enter your username/password.
echo 5. Start the service.
echo ----------------------------------------------------

:: 6. Start Service
echo [INFO] Attempting to start service (might fail if Log On not set)...
"%PYTHON_EXE%" "%SCRIPT_PATH%" start
if %errorlevel% NEQ 0 (
    echo [ERROR] Failed to start service. Check Event Viewer.
    echo         Did you set the Log On user?
) else (
    echo [SUCCESS] Service started.
)

pause
