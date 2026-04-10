# Insider Threat Logger Service - Installation Instructions

**Note**: We are now using the Python Service Framework (`pywin32`) to properly handle USB device events. NSSM is not used.

1.  **Prerequisites**:
    -   Python must be installed at `c:\Users\flame\Desktop\Insider Fraud Detection\.venv\Scripts\python.exe`.
    -   `pywin32` libraries are installed (part of your virtual environment).

2.  **Installation**:
    -   Right-click `install_service.bat` and select **"Run as administrator"**.
    -   This script will clean up any old services and install the new "Insider Threat Logger Service".

3.  **Permissions / Start**:
    -   Open **Services** (`Win+R` -> `services.msc`).
    -   Find **"Insider Threat Logger Service"**.
    -   Right-click -> **Properties** -> **Log On** tab.
    -   Change from "Local System" to **"This account"**.
    -   Enter your Windows username (`.\flame`) and your password.
    -   Click OK.
    -   Right-click the service -> **Start**.

4.  **Verification**:
    -   Insert a USB drive.
    -   Create or edit a file on your Desktop.
    -   Check `c:\Users\flame\Desktop\Insider Fraud Detection\local_activity_log.csv` for updates (every 60s).
    -   Check `c:\Users\flame\Desktop\Insider Fraud Detection\service.log` for debug info.
