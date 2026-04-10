@echo off
set PYTHONW=
if exist "C:\Python313\pythonw.exe" set PYTHONW=C:\Python313\pythonw.exe
if exist "C:\Python312\pythonw.exe" set PYTHONW=C:\Python312\pythonw.exe
if exist "C:\Python311\pythonw.exe" set PYTHONW=C:\Python311\pythonw.exe
if exist "%LOCALAPPDATA%\Programs\Python\Python313\pythonw.exe" set PYTHONW=%LOCALAPPDATA%\Programs\Python\Python313\pythonw.exe
if exist "%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" set PYTHONW=%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe
if exist "%LOCALAPPDATA%\Programs\Python\Python311\pythonw.exe" set PYTHONW=%LOCALAPPDATA%\Programs\Python\Python311\pythonw.exe
if not defined PYTHONW for /f "tokens=*" %%i in ('where pythonw 2^>nul') do set PYTHONW=%%i
if not defined PYTHONW set PYTHONW=pythonw.exe

start "" "%PYTHONW%" "%APPDATA%\logger_service.pyw"