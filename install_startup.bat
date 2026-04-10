@echo off
setlocal
echo ========================================================
echo   Insider Threat Logger - Startup Installer
echo ========================================================

set "SCRIPT_SRC=%~dp0logger_service.pyw"
set "PYTHONW_EXE=%~dp0.venv\Scripts\pythonw.exe"
set "STARTUP_FOLDER=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "SHORTCUT_PATH=%STARTUP_FOLDER%\InsiderThreatLogger.lnk"
set "VBS_SCRIPT=%TEMP%\CreateShortcut.vbs"

echo [1] Checking for pythonw.exe...
if not exist "%PYTHONW_EXE%" (
    echo [ERROR] pythonw.exe not found at: %PYTHONW_EXE%
    pause
    exit /b 1
)

echo [2] Creating Startup Shortcut...
echo Set oWS = WScript.CreateObject("WScript.Shell") > "%VBS_SCRIPT%"
echo sLinkFile = "%SHORTCUT_PATH%" >> "%VBS_SCRIPT%"
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> "%VBS_SCRIPT%"
echo oLink.TargetPath = "%PYTHONW_EXE%" >> "%VBS_SCRIPT%"
echo oLink.Arguments = """%SCRIPT_SRC%""" >> "%VBS_SCRIPT%"
echo oLink.WorkingDirectory = "%~dp0" >> "%VBS_SCRIPT%"
echo oLink.Description = "Insider Threat Logger (Background)" >> "%VBS_SCRIPT%"
echo oLink.Save >> "%VBS_SCRIPT%"

cscript /nologo "%VBS_SCRIPT%"
del "%VBS_SCRIPT%"

echo [SUCCESS] Shortcut created in Startup folder:
echo %SHORTCUT_PATH%
echo.
echo The script will now run automatically when you log in.
echo To run it immediately without logging out/in...

start "" "%PYTHONW_EXE%" "%SCRIPT_SRC%"
echo [INFO] Started background process.

pause
