"""
USB Monitor — Detect USB device insertions and removals.
Works on Windows (via WMI) with a cross-platform fallback (via psutil).

Usage:
    python usb_monitor.py           # Watch for USB events
    python usb_monitor.py --list    # List currently connected USB devices
"""

import sys
import time
import threading
import platform
from datetime import datetime


class USBEvent:
    """Represents a USB insertion or removal event."""

    def __init__(self, event_type: str, device_name: str, device_id: str = "",
                 drive_letter: str = "", extra: dict | None = None):
        self.event_type = event_type  # "INSERT" or "REMOVE"
        self.device_name = device_name
        self.device_id = device_id
        self.drive_letter = drive_letter
        self.timestamp = datetime.now().isoformat()
        self.extra = extra or {}

    def to_dict(self) -> dict:
        return {
            "event_type": self.event_type,
            "device_name": self.device_name,
            "device_id": self.device_id,
            "drive_letter": self.drive_letter,
            "timestamp": self.timestamp,
            **self.extra,
        }

    def __str__(self):
        icon = "🔌" if self.event_type == "INSERT" else "⏏️"
        drive = f" ({self.drive_letter})" if self.drive_letter else ""
        return f"{icon} [{self.timestamp}] {self.event_type}: {self.device_name}{drive}"


class USBMonitorWindows:
    """
    Monitor USB events on Windows using WMI.
    Watches Win32_USBControllerDevice for insertions/removals,
    and Win32_LogicalDisk for new drive letters.
    """

    def __init__(self):
        try:
            import wmi
            self.wmi = wmi
            self.c = wmi.WMI()
        except ImportError:
            print("ERROR: wmi package required. Install with: pip install wmi pywin32")
            sys.exit(1)

        self.events: list[USBEvent] = []
        self.callbacks: list = []
        self._running = False
        self._thread: threading.Thread | None = None

    def list_usb_devices(self) -> list[dict]:
        """List currently connected USB devices."""
        devices = []
        for usb in self.c.Win32_USBControllerDevice():
            dependent = usb.Dependent
            device_id = dependent.DeviceID if hasattr(dependent, "DeviceID") else str(dependent)
            name = dependent.Name if hasattr(dependent, "Name") else device_id
            devices.append({
                "name": name,
                "device_id": device_id,
            })

        # Also add removable drives
        for disk in self.c.Win32_LogicalDisk():
            if disk.DriveType == 2:  # Removable
                devices.append({
                    "name": f"Removable Drive {disk.Caption}",
                    "device_id": disk.DeviceID,
                    "drive_letter": disk.Caption,
                    "size_gb": round(int(disk.Size or 0) / (1024**3), 2) if disk.Size else 0,
                    "free_gb": round(int(disk.FreeSpace or 0) / (1024**3), 2) if disk.FreeSpace else 0,
                })
        return devices

    def on_event(self, callback):
        """Register a callback for USB events: callback(USBEvent)."""
        self.callbacks.append(callback)

    def _fire(self, event: USBEvent):
        self.events.append(event)
        for cb in self.callbacks:
            try:
                cb(event)
            except Exception as e:
                print(f"  Callback error: {e}")

    def start(self):
        """Start watching for USB events in a background thread."""
        self._running = True
        self._thread = threading.Thread(target=self._watch_loop, daemon=True)
        self._thread.start()

    def _watch_loop(self):
        """Poll for USB drive changes (portable approach using drive letters)."""
        known_drives = self._get_removable_drives()

        while self._running:
            time.sleep(2)  # Poll every 2 seconds
            current_drives = self._get_removable_drives()

            # New drives
            for drive, info in current_drives.items():
                if drive not in known_drives:
                    event = USBEvent(
                        event_type="INSERT",
                        device_name=info.get("volume_name", "USB Drive"),
                        device_id=drive,
                        drive_letter=drive,
                        extra={
                            "size_gb": info.get("size_gb", 0),
                            "filesystem": info.get("filesystem", ""),
                        }
                    )
                    self._fire(event)

            # Removed drives
            for drive, info in known_drives.items():
                if drive not in current_drives:
                    event = USBEvent(
                        event_type="REMOVE",
                        device_name=info.get("volume_name", "USB Drive"),
                        device_id=drive,
                        drive_letter=drive,
                    )
                    self._fire(event)

            known_drives = current_drives

    def _get_removable_drives(self) -> dict:
        """Get currently mounted removable drives."""
        drives = {}
        try:
            for disk in self.c.Win32_LogicalDisk():
                if disk.DriveType == 2:  # Removable
                    drives[disk.Caption] = {
                        "volume_name": disk.VolumeName or "USB Drive",
                        "size_gb": round(int(disk.Size or 0) / (1024**3), 2) if disk.Size else 0,
                        "filesystem": disk.FileSystem or "",
                    }
        except Exception:
            pass
        return drives

    def stop(self):
        self._running = False

    def get_events(self) -> list[dict]:
        return [e.to_dict() for e in self.events]


class USBMonitorCrossPlatform:
    """
    Fallback USB monitor using psutil — works on any OS.
    Detects new disk partitions appearing (USB drives mounted).
    """

    def __init__(self):
        try:
            import psutil
            self.psutil = psutil
        except ImportError:
            print("ERROR: psutil required. Install with: pip install psutil")
            sys.exit(1)

        self.events: list[USBEvent] = []
        self.callbacks: list = []
        self._running = False
        self._thread: threading.Thread | None = None

    def list_usb_devices(self) -> list[dict]:
        """List removable partitions."""
        devices = []
        for part in self.psutil.disk_partitions():
            if "removable" in part.opts.lower() or "cdrom" not in part.opts.lower():
                try:
                    usage = self.psutil.disk_usage(part.mountpoint)
                    devices.append({
                        "name": part.device,
                        "mountpoint": part.mountpoint,
                        "filesystem": part.fstype,
                        "size_gb": round(usage.total / (1024**3), 2),
                    })
                except Exception:
                    devices.append({
                        "name": part.device,
                        "mountpoint": part.mountpoint,
                        "filesystem": part.fstype,
                    })
        return devices

    def on_event(self, callback):
        self.callbacks.append(callback)

    def _fire(self, event: USBEvent):
        self.events.append(event)
        for cb in self.callbacks:
            try:
                cb(event)
            except Exception as e:
                print(f"  Callback error: {e}")

    def start(self):
        self._running = True
        self._thread = threading.Thread(target=self._watch_loop, daemon=True)
        self._thread.start()

    def _watch_loop(self):
        known = {p.mountpoint for p in self.psutil.disk_partitions()}
        while self._running:
            time.sleep(2)
            current = {p.mountpoint for p in self.psutil.disk_partitions()}

            for mp in current - known:
                event = USBEvent("INSERT", mp, drive_letter=mp)
                self._fire(event)

            for mp in known - current:
                event = USBEvent("REMOVE", mp, drive_letter=mp)
                self._fire(event)

            known = current

    def stop(self):
        self._running = False

    def get_events(self) -> list[dict]:
        return [e.to_dict() for e in self.events]


def get_usb_monitor():
    """Factory: return the best USB monitor for this platform."""
    if platform.system() == "Windows":
        try:
            return USBMonitorWindows()
        except Exception:
            print("WMI not available, falling back to cross-platform monitor.")
            return USBMonitorCrossPlatform()
    else:
        return USBMonitorCrossPlatform()


# ── CLI ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    monitor = get_usb_monitor()

    if "--list" in sys.argv:
        print("\n📎 Connected USB / Removable Devices:")
        print("-" * 60)
        devices = monitor.list_usb_devices()
        if not devices:
            print("  No removable devices found.")
        for d in devices:
            print(f"  • {d.get('name', 'Unknown')}  {d.get('drive_letter', d.get('mountpoint', ''))}")
            if "size_gb" in d:
                print(f"    Size: {d['size_gb']} GB | FS: {d.get('filesystem', 'N/A')}")
        print()
        sys.exit(0)

    print(f"\n🔌 USB Monitor — Watching for insertions/removals")
    print(f"   Platform: {platform.system()}")
    print(f"   Press Ctrl+C to stop\n")

    # Register a print callback
    monitor.on_event(lambda e: print(f"  {e}"))
    monitor.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        monitor.stop()
        print("\nStopped.")

    events = monitor.get_events()
    if events:
        print(f"\n📋 Event Log ({len(events)} events):")
        for e in events:
            print(f"  [{e['timestamp']}] {e['event_type']}: {e['device_name']} {e.get('drive_letter', '')}")
