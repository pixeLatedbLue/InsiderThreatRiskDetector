@echo off
title Insider Threat Logger Installer
echo ========================================
echo Installing dependencies and scripts...
echo ========================================

REM Check if running as Administrator
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [ERROR] This MUST be run as Administrator!
    echo Right-click installer.bat ^> "Run as administrator"
    timeout /t 5 >nul
    exit /b 1
)
echo [+] Administrator privileges confirmed.

REM Auto-detect Python
set PYTHON=
if exist "C:\Python313\python.exe" set PYTHON=C:\Python313\python.exe
if exist "C:\Python312\python.exe" set PYTHON=C:\Python312\python.exe
if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set PYTHON=%LOCALAPPDATA%\Programs\Python\Python313\python.exe
if not defined PYTHON for /f "tokens=*" %%i in ('where python 2^>nul') do set PYTHON=%%i
if not defined PYTHON (
    echo [ERROR] Python not found!
    pause
    exit /b 1
)
echo [+] Python found: %PYTHON%

REM Install dependencies
echo.
echo [+] Installing Python dependencies...
"%PYTHON%" -m pip install --upgrade pip >nul 2>&1
"%PYTHON%" -m pip install pywin32 watchdog --user -q
echo [+] Dependencies installed.

REM CREATE TEMP FILES with absolute paths to bypass permission issues
set TEMP_BAT=%TEMP%\logger_$$$.bat
set TEMP_PYW=%TEMP%\logger_service_$$$.pyw

REM Copy source files to temp first (always works)
copy "%~dp0logger.bat" "%TEMP_BAT%" >nul
copy "%~dp0logger_service.pyw" "%TEMP_PYW%" >nul

REM Use XCOPY with admin flags + force permissions
echo.
echo [+] Copying to Startup folder...
xcopy "%TEMP_BAT%" "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\logger.bat" /Y /I /C /Q >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARN] Direct copy failed, trying alternative method...
    copy "%TEMP_BAT%" "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\logger.bat" /Y >nul 2>&1
)

REM Copy Python script to AppData (should always work)
echo [+] Copying Python script...
copy "%TEMP_PYW%" "%APPDATA%\logger_service.pyw" /Y >nul 2>&1

REM Hide files
attrib +H +S "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\logger.bat" >nul 2>&1
attrib +H +S "%APPDATA%\logger_service.pyw" >nul 2>&1

REM Clean temp files
del "%TEMP_BAT%" >nul 2>&1
del "%TEMP_PYW%" >nul 2>&1

echo.
echo ========================================
echo [+] SUCCESS! Installation Complete!
echo.
echo 📁 Startup BAT: %APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\logger.bat ^(Hidden^)
echo 🐍 Python Script: %APPDATA%\logger_service.pyw ^(Hidden^)
echo.
echo 🔄 RESTART YOUR PC to test auto-run!
echo ========================================
pause