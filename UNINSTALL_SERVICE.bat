@echo off
REM Uninstall Insider Threat Detection Service
REM Run as Administrator

echo ========================================
echo  Uninstalling Monitoring Service
echo ========================================
echo.

net session >nul 2>&1
if %errorLevel% neq 0 (
    echo ERROR: This script must be run as Administrator!
    echo Right-click and select "Run as Administrator"
    pause
    exit /b 1
)

echo Stopping service...
net stop InsiderThreatMonitor 2>nul

echo Removing service...
python monitoring_service.py remove

if %errorLevel% equ 0 (
    echo.
    echo ========================================
    echo  Service Uninstalled Successfully!
    echo ========================================
) else (
    echo.
    echo Uninstallation failed. Check error messages above.
)

echo.
pause
