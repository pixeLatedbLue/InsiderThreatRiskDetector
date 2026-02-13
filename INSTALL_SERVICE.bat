@echo off
REM Install Insider Threat Detection Service
REM Run as Administrator

echo ========================================
echo  Installing Monitoring Service
echo ========================================
echo.

net session >nul 2>&1
if %errorLevel% neq 0 (
    echo ERROR: This script must be run as Administrator!
    echo Right-click and select "Run as Administrator"
    pause
    exit /b 1
)

echo Installing service...
python monitoring_service.py install

if %errorLevel% equ 0 (
    echo.
    echo ========================================
    echo  Installation Successful!
    echo ========================================
    echo.
    echo Would you like to start the service now? (Y/N)
    set /p start_now=
    
    if /i "%start_now%"=="Y" (
        net start InsiderThreatMonitor
        echo.
        echo Service started successfully!
    )
) else (
    echo.
    echo Installation failed. Check error messages above.
)

echo.
pause
