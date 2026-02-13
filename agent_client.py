"""
Remote Agent Client — Run this on target machines to report USB events
and system stats back to the monitoring server.

Usage:
    python agent_client.py --server 192.168.1.100:5050
    python agent_client.py --server 192.168.1.100:5050 --interval 10
"""

import sys
import time
import socket
import platform
import argparse
import json
import threading
from datetime import datetime

try:
    import psutil
except ImportError:
    print("ERROR: psutil required. Install with: pip install psutil")
    sys.exit(1)

try:
    import requests
except ImportError:
    print("ERROR: requests required. Install with: pip install requests")
    sys.exit(1)

# Import USB monitor (works cross-platform)
from usb_monitor import get_usb_monitor


def get_machine_info() -> dict:
    """Collect basic machine identity info."""
    hostname = socket.gethostname()
    try:
        local_ip = socket.gethostbyname(hostname)
    except Exception:
        local_ip = "unknown"

    return {
        "hostname": hostname,
        "ip": local_ip,
        "os": platform.system(),
        "os_version": platform.version(),
        "machine": platform.machine(),
        "processor": platform.processor(),
    }


def get_system_stats() -> dict:
    """Collect current system resource stats."""
    cpu_percent = psutil.cpu_percent(interval=1)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/") if platform.system() != "Windows" else psutil.disk_usage("C:\\")
    net = psutil.net_io_counters()

    return {
        "timestamp": datetime.now().isoformat(),
        "cpu_percent": cpu_percent,
        "ram_total_gb": round(mem.total / (1024**3), 2),
        "ram_used_gb": round(mem.used / (1024**3), 2),
        "ram_percent": mem.percent,
        "disk_total_gb": round(disk.total / (1024**3), 2),
        "disk_used_gb": round(disk.used / (1024**3), 2),
        "disk_percent": disk.percent,
        "net_bytes_sent": net.bytes_sent,
        "net_bytes_recv": net.bytes_recv,
        "net_packets_sent": net.packets_sent,
        "net_packets_recv": net.packets_recv,
    }


class AgentClient:
    """Reports data to the monitoring server over HTTP."""

    def __init__(self, server_url: str, interval: int = 15):
        self.server_url = server_url.rstrip("/")
        self.interval = interval
        self.machine_info = get_machine_info()
        self._running = False

        # USB monitor
        self.usb_monitor = get_usb_monitor()
        self._pending_usb_events: list[dict] = []
        self.usb_monitor.on_event(self._on_usb_event)

    def _on_usb_event(self, event):
        """Queue USB events for next report."""
        self._pending_usb_events.append(event.to_dict())
        print(f"  {event}")
        # Send immediately for USB events
        self._send_usb_event(event.to_dict())

    def _send_usb_event(self, event_data: dict):
        """Immediately report a USB event to the server."""
        payload = {
            "type": "usb_event",
            "machine": self.machine_info,
            "event": event_data,
        }
        try:
            resp = requests.post(
                f"{self.server_url}/api/agent/usb",
                json=payload,
                timeout=5,
            )
            if resp.status_code == 200:
                print(f"  ✅ USB event reported to server")
            else:
                print(f"  ⚠️ Server responded {resp.status_code}")
        except requests.ConnectionError:
            print(f"  ⚠️ Cannot reach server at {self.server_url}")
        except Exception as e:
            print(f"  ⚠️ Report failed: {e}")

    def _send_stats(self):
        """Send system stats to the server."""
        stats = get_system_stats()
        payload = {
            "type": "stats",
            "machine": self.machine_info,
            "stats": stats,
        }
        try:
            resp = requests.post(
                f"{self.server_url}/api/agent/stats",
                json=payload,
                timeout=5,
            )
            if resp.status_code == 200:
                pass  # Silent success for periodic stats
            else:
                print(f"  ⚠️ Stats report: server responded {resp.status_code}")
        except requests.ConnectionError:
            pass  # Suppress repeated connection errors for stats
        except Exception as e:
            print(f"  ⚠️ Stats report failed: {e}")

    def start(self):
        """Start the agent: USB monitoring + periodic stats reporting."""
        self._running = True

        print(f"\n🕵️ Insider Fraud Detection — Remote Agent")
        print(f"   Machine  : {self.machine_info['hostname']} ({self.machine_info['ip']})")
        print(f"   OS       : {self.machine_info['os']} {self.machine_info['os_version']}")
        print(f"   Server   : {self.server_url}")
        print(f"   Interval : {self.interval}s")
        print(f"   Press Ctrl+C to stop\n")

        # Start USB monitoring
        self.usb_monitor.start()
        print("  ✅ USB monitor started")

        # Register with server
        self._register()

        # Periodic stats loop
        try:
            while self._running:
                self._send_stats()
                time.sleep(self.interval)
        except KeyboardInterrupt:
            print("\nShutting down agent...")
            self.stop()

    def _register(self):
        """Register this agent with the server."""
        payload = {
            "type": "register",
            "machine": self.machine_info,
        }
        try:
            resp = requests.post(
                f"{self.server_url}/api/agent/register",
                json=payload,
                timeout=5,
            )
            if resp.status_code == 200:
                print(f"  ✅ Registered with server")
            else:
                print(f"  ⚠️ Registration response: {resp.status_code}")
        except requests.ConnectionError:
            print(f"  ⚠️ Cannot reach server — will retry on next stats cycle")
        except Exception as e:
            print(f"  ⚠️ Registration failed: {e}")

    def stop(self):
        self._running = False
        self.usb_monitor.stop()
        print("  Agent stopped.")


# ── CLI ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Insider Fraud Detection — Remote Agent")
    parser.add_argument("--server", required=True,
                        help="Monitoring server URL, e.g. http://192.168.1.100:5050")
    parser.add_argument("--interval", type=int, default=15,
                        help="Stats reporting interval in seconds (default: 15)")
    args = parser.parse_args()

    server_url = args.server
    if not server_url.startswith("http"):
        server_url = f"http://{server_url}"

    agent = AgentClient(server_url=server_url, interval=args.interval)
    agent.start()
