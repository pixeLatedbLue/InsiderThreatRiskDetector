# Insider Threat Logger - Standalone Usage

This script runs locally (not as a service) to monitor USB insertions and File Activity.

## How to Run
1.  Double-click `run_logger.bat`.
2.  A terminal window will open showing the status.
3.  Minimize the window to keep it running in the background.

## Features
-   **USB Monitoring**: Detects device insertions.
-   **File Monitoring**: Logs file access/modifications on Desktop.
-   **CSV Logging**: Writes to `local_activity_log.csv` every 60 seconds.

## Columns
-   `user`: Current username.
-   `usb_insertions`: Count of USB devices inserted in the last minute.
-   `files_accessed`: Count of file operations in the last minute.
-   `sensitive_files_accessed`: Count of files with "sensitive", "secret", or "confidential" in their name.

## Stopping
-   Click the close (X) button on the terminal window or press Ctrl+C inside it.
