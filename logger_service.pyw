import win32gui
import win32api
import win32con
import win32file
import win32event
import win32gui_struct
struct = win32gui_struct.struct
pywintypes = win32gui_struct.pywintypes
import ctypes
import os
import csv
import sys
import threading
import time
from datetime import datetime

# Redirect output for .pyw execution
if sys.executable.endswith("pythonw.exe"):
    sys.stdout = open(r"c:\Users\flame\Desktop\Insider Fraud Detection\logger_background.log", "a")
    sys.stderr = sys.stdout

# Watchdog imports
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# --- USB MONITORING SETUP ---
GUID_DEVINTERFACE_USB_DEVICE = "{A5DCBF10-6530-11D2-901F-00C04FB951ED}"
DBT_DEVICEARRIVAL = 0x8000
DBT_DEVICEREMOVECOMPLETE = 0x8004
WM_DEVICECHANGE = 0x0219

# User-provided monkey patch for UnpackDEV_BROADCAST
def _UnpackDEV_BROADCAST(lparam):
    if lparam == 0: return None
    hdr_format = "iii"
    hdr_size = struct.calcsize(hdr_format)
    hdr_buf = win32gui.PyGetMemory(lparam, hdr_size)
    size, devtype, reserved = struct.unpack("iii", hdr_buf)
    
    # Due to x64 alignment issues, we need to use the full format string over
    # the entire buffer.  ie, on x64:
    # calcsize('iiiP') != calcsize('iii')+calcsize('P')
    buf = win32gui.PyGetMemory(lparam, size)

    extra = {}
    if devtype == win32con.DBT_DEVTYP_DEVICEINTERFACE:
        fmt = hdr_format + "16s"
        fw_len = struct.calcsize(fmt)
        if len(buf) >= fw_len:
            _, _, _, guid_bytes = struct.unpack(fmt, buf[:fw_len])
            extra['classguid'] = pywintypes.IID(guid_bytes, True)
            extra['name'] = ctypes.wstring_at(lparam + fw_len)
        else:
            extra['name'] = "Unknown USB Device"
    else:
        # Just return basic info for other types
        pass
        
    return win32gui_struct.DEV_BROADCAST_INFO(devtype, **extra)

win32gui_struct.UnpackDEV_BROADCAST = _UnpackDEV_BROADCAST


# --- GLOBAL METRICS ---
class Metrics:
    usb_insertions = 0
    files_accessed = 0
    sensitive_files_accessed = 0
    lock = threading.Lock()

    @classmethod
    def increment_usb(cls, details=""):
        with cls.lock:
            cls.usb_insertions += 1
            print(f"[{datetime.now()}] USB Inserted: {details}")

    @classmethod
    def increment_file(cls, path):
        with cls.lock:
            cls.files_accessed += 1
            if "sensitive" in path.lower() or "secret" in path.lower() or "confidential" in path.lower():
                cls.sensitive_files_accessed += 1
                print(f"[{datetime.now()}] Sensitive File Access: {path}")

    @classmethod
    def reset(cls):
        with cls.lock:
            cls.usb_insertions = 0
            cls.files_accessed = 0
            cls.sensitive_files_accessed = 0

# --- FILE MONITORING HANDLER ---
class MyHandler(FileSystemEventHandler):
    def on_modified(self, event):
        if not event.is_directory:
            Metrics.increment_file(event.src_path)
    def on_created(self, event):
        if not event.is_directory:
            Metrics.increment_file(event.src_path)
    def on_deleted(self, event):
        if not event.is_directory:
            Metrics.increment_file(event.src_path)
    def on_moved(self, event):
        if not event.is_directory:
            Metrics.increment_file(event.src_path)


# --- HIDDEN WINDOW FOR USB EVENTS ---
class USBDetector:
    def __init__(self):
        message_map = {
            WM_DEVICECHANGE: self.onDeviceChange
        }

        wc = win32gui.WNDCLASS()
        hinst = wc.hInstance = win32api.GetModuleHandle(None)
        wc.lpszClassName = "USBDetectorWindow"
        wc.lpfnWndProc = message_map 
        classAtom = win32gui.RegisterClass(wc)
        
        # Create Hidden Window
        self.hwnd = win32gui.CreateWindow(
            classAtom,
            "USB Detection Window",
            0, 0, 0, 0, 0,
            0, 0, hinst, None
        )

        # Register for Device Notifications
        filter = win32gui_struct.PackDEV_BROADCAST_DEVICEINTERFACE(
            GUID_DEVINTERFACE_USB_DEVICE
        )
        self.hDevNotify = win32gui.RegisterDeviceNotification(
            self.hwnd,
            filter,
            win32con.DEVICE_NOTIFY_WINDOW_HANDLE
        )
        
    def onDeviceChange(self, hwnd, msg, wparam, lparam):
        if wparam == DBT_DEVICEARRIVAL:
            try:
                info = win32gui_struct.UnpackDEV_BROADCAST(lparam)
                Metrics.increment_usb(info.name)
            except:
                Metrics.increment_usb("Unknown Device")
        return 1

# --- LOGGING LOOP ---
LOG_FILE_PATH = r"%APPDATA%\local_activity_log.csv"

def csv_logger_loop():
    headers = ["user", "usb_insertions", "files_accessed", "sensitive_files_accessed"]
    user = os.environ.get('USERNAME', 'flame')
    
    if not os.path.exists(LOG_FILE_PATH):
         with open(LOG_FILE_PATH, mode='w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(headers)

    print(f"[{datetime.now()}] Logging started to: {LOG_FILE_PATH}")

    while True:
        time.sleep(60)
        try:
            row = [
                user,
                Metrics.usb_insertions,
                Metrics.files_accessed,
                Metrics.sensitive_files_accessed
            ]
            
            with open(LOG_FILE_PATH, mode='a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(row)
            
            print(f"[{datetime.now()}] Logged metrics: {row}")
            Metrics.reset()
            
        except Exception as e:
            print(f"Error logging CSV: {e}")

# --- MAIN ---
if __name__ == '__main__':
    print("---------------------------------------------------")
    print("Insider Threat Logger (Standalone Mode)")
    print("Monitors: USB Insertions, File Access")
    print("Logs to: local_activity_log.csv")
    print("---------------------------------------------------")

    # 1. Start File Monitor (Thread)
    path_to_watch = r"c:\Users\flame\Desktop"
    observer = Observer()
    observer.schedule(MyHandler(), path_to_watch, recursive=True)
    observer.start()
    print(f"[*] File Monitor active on: {path_to_watch}")

    # 2. Start CSV Logger (Thread)
    csv_thread = threading.Thread(target=csv_logger_loop, daemon=True)
    csv_thread.start()
    print(f"[*] CSV Logger active (every 60s)")

    # 3. Start USB Monitor (Main Thread Message Loop)
    print(f"[*] USB Monitor active (Window Message Loop)")
    usb_detector = USBDetector()
    
    try:
        win32gui.PumpMessages()
    except KeyboardInterrupt:
        print("\nStopping...")
        observer.stop()
        observer.join()
