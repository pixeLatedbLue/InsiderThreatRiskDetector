import win32gui
import win32api
import win32con
import win32file
import win32event
import win32gui_struct
import ctypes
import os
import csv
import sys
import threading
import time
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Fix paths for .pyw execution - CRITICAL FIX
APPDATA = os.getenv('APPDATA')
DESKTOP_PATH = os.path.join(os.getenv('USERPROFILE'), 'Desktop')

# Redirect output for .pyw execution (fixed)
if sys.executable.endswith("pythonw.exe"):
    sys.stdout = open(os.path.join(APPDATA, "logger_background.log"), "a")
    sys.stderr = sys.stdout

struct = win32gui_struct.struct
pywintypes = win32gui_struct.pywintypes

# --- USB MONITORING SETUP ---
GUID_DEVINTERFACE_USB_DEVICE = "{A5DCBF10-6530-11D2-901F-00C04FB951ED}"
DBT_DEVICEARRIVAL = 0x8000
DBT_DEVICEREMOVECOMPLETE = 0x8004
WM_DEVICECHANGE = 0x0219

# Global USB detector reference
usb_detector = None

# User-provided monkey patch for UnpackDEV_BROADCAST (fixed)
def _UnpackDEV_BROADCAST(lparam):
    if lparam == 0: 
        return None
    try:
        hdr_format = "iii"
        hdr_size = struct.calcsize(hdr_format)
        hdr_buf = win32gui.PyGetMemory(lparam, hdr_size)
        size, devtype, reserved = struct.unpack("iii", hdr_buf)
        
        buf = win32gui.PyGetMemory(lparam, size)
        extra = {}
        
        if devtype == win32con.DBT_DEVTYP_DEVICEINTERFACE:
            fmt = hdr_format + "16s"
            fw_len = struct.calcsize(fmt)
            if len(buf) >= fw_len:
                _, _, _, guid_bytes = struct.unpack(fmt, buf[:fw_len])
                extra['classguid'] = pywintypes.IID(guid_bytes, True)
                # Safer string extraction
                try:
                    extra['name'] = ctypes.wstring_at(lparam + fw_len).rstrip('\x00')
                except:
                    extra['name'] = "USB Device"
            else:
                extra['name'] = "Unknown USB Device"
        return win32gui_struct.DEV_BROADCAST_INFO(devtype, **extra)
    except:
        return win32gui_struct.DEV_BROADCAST_INFO(win32con.DBT_DEVTYP_DEVICEINTERFACE, name="USB Device")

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
            if any(keyword in path.lower() for keyword in ["sensitive", "secret", "confidential", "password"]):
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

# --- FIXED HIDDEN WINDOW FOR USB EVENTS ---
def WindowProc(hwnd, msg, wparam, lparam):  # FIXED: Global function, correct signature
    global usb_detector
    if msg == WM_DEVICECHANGE and usb_detector:
        usb_detector.onDeviceChange(hwnd, msg, wparam, lparam)
    return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)

class USBDetector:
    def __init__(self):
        global usb_detector
        self.hwnd = None
        
        # FIXED: Proper WindowProc setup
        wc = win32gui.WNDCLASS()
        hinst = wc.hInstance = win32api.GetModuleHandle(None)
        wc.lpszClassName = "USBDetectorWindow"
        wc.lpfnWndProc = WindowProc  # FIXED: Direct function reference
        
        try:
            classAtom = win32gui.RegisterClass(wc)
            self.hwnd = win32gui.CreateWindow(
                classAtom,
                "USB Detection Window",
                0, 0, 0, 0, 0,  # Hidden window
                0, 0, hinst, None
            )
            
            # Register for Device Notifications
            filter_ = win32gui_struct.PackDEV_BROADCAST_DEVICEINTERFACE(
                GUID_DEVINTERFACE_USB_DEVICE
            )
            self.hDevNotify = win32gui.RegisterDeviceNotification(
                self.hwnd,
                filter_,
                win32con.DEVICE_NOTIFY_WINDOW_HANDLE
            )
            usb_detector = self  # Set global reference
            print(f"[*] USB Detector window created: {self.hwnd}")
            
        except Exception as e:
            print(f"[ERROR] USB Detector init failed: {e}")
    
    def onDeviceChange(self, hwnd, msg, wparam, lparam):
        try:
            if wparam == DBT_DEVICEARRIVAL:
                info = win32gui_struct.UnpackDEV_BROADCAST(lparam)
                if info:
                    Metrics.increment_usb(info.name or "Unknown USB")
                else:
                    Metrics.increment_usb("USB Device")
        except Exception as e:
            Metrics.increment_usb("USB Device (error)")
        return 1

    def cleanup(self):
        if self.hDevNotify:
            win32gui.UnregisterDeviceNotification(self.hDevNotify)
        if self.hwnd:
            win32gui.DestroyWindow(self.hwnd)

# --- LOGGING LOOP (FIXED PATHS) ---
LOG_FILE_PATH = os.path.join(APPDATA, "local_activity_log.csv")

def csv_logger_loop():
    headers = ["timestamp", "user", "usb_insertions", "files_accessed", "sensitive_files_accessed"]
    user = os.environ.get('USERNAME', 'unknown')
    
    # Create CSV with headers if not exists
    if not os.path.exists(LOG_FILE_PATH):
        with open(LOG_FILE_PATH, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(headers)
    
    print(f"[{datetime.now()}] Logging to: {LOG_FILE_PATH}")
    
    while True:
        time.sleep(60)  # Log every minute
        try:
            row = [
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                user,
                Metrics.usb_insertions,
                Metrics.files_accessed,
                Metrics.sensitive_files_accessed
            ]
            
            with open(LOG_FILE_PATH, 'a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(row)
            
            print(f"[{datetime.now()}] Logged: {row}")
            Metrics.reset()
            
        except Exception as e:
            print(f"[ERROR] CSV logging failed: {e}")

# --- MAIN ---
if __name__ == '__main__':
    print("---------------------------------------------------")
    print("Insider Threat Logger v2.0 (Fixed & Production Ready)")
    print(f"Logs to: {LOG_FILE_PATH}")
    print(f"Monitoring: {DESKTOP_PATH}")
    print("---------------------------------------------------")

    # 1. Start File Monitor
    observer = Observer()
    observer.schedule(MyHandler(), DESKTOP_PATH, recursive=True)
    observer.start()
    print(f"[*] File Monitor: {DESKTOP_PATH} (recursive)")

    # 2. Start CSV Logger
    csv_thread = threading.Thread(target=csv_logger_loop, daemon=True)
    csv_thread.start()
    print("[*] CSV Logger: Every 60 seconds")

    # 3. Start USB Monitor
    try:
        usb_detector = USBDetector()
        print("[*] USB Monitor: Active (Hidden Window)")
        
        # Message pump - keeps script running
        win32gui.PumpMessages()
        
    except KeyboardInterrupt:
        print("\n[INFO] Shutting down...")
    except Exception as e:
        print(f"[ERROR] Main loop failed: {e}")
    finally:
        if 'usb_detector' in locals() and usb_detector:
            usb_detector.cleanup()
        observer.stop()
        observer.join()
        print("[INFO] All monitors stopped.")