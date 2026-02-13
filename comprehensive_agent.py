"""
Comprehensive Monitoring Agent — Advanced insider threat detection
Monitors USB, file transfers, network activity, processes, and more

Usage:
    python comprehensive_agent.py --server 192.168.1.100:5050
    python comprehensive_agent.py --server 192.168.1.100:5050 --interval 10
"""

import sys
import time
import socket
import platform
import argparse
import json
import threading
import hashlib
import os
from datetime import datetime
from pathlib import Path
from collections import defaultdict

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

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
except ImportError:
    print("WARNING: watchdog not installed. File monitoring disabled.")
    print("Install with: pip install watchdog")
    Observer = None
    FileSystemEventHandler = None

# Import USB monitor
from usb_monitor import get_usb_monitor


# ═══════════════════════════════════════════════════════════════════════
# File System Monitor
# ═══════════════════════════════════════════════════════════════════════

class FileTransferMonitor(FileSystemEventHandler if FileSystemEventHandler else object):
    """Monitor file operations on USB drives and sensitive directories."""
    
    def __init__(self, callback):
        super().__init__()
        self.callback = callback
        self.file_transfers = []
        
    def on_created(self, event):
        if not event.is_directory:
            self._log_event("created", event.src_path)
    
    def on_deleted(self, event):
        if not event.is_directory:
            self._log_event("deleted", event.src_path)
    
    def on_modified(self, event):
        if not event.is_directory:
            self._log_event("modified", event.src_path)
    
    def on_moved(self, event):
        if not event.is_directory:
            self._log_event("moved", event.src_path, event.dest_path)
    
    def _log_event(self, operation, src_path, dest_path=None):
        """Log file operation."""
        try:
            file_info = {
                "timestamp": datetime.now().isoformat(),
                "operation": operation,
                "path": src_path,
                "filename": os.path.basename(src_path),
            }
            
            if dest_path:
                file_info["dest_path"] = dest_path
                file_info["dest_filename"] = os.path.basename(dest_path)
            
            # Get file size if it still exists
            if operation != "deleted" and os.path.exists(src_path):
                try:
                    stat = os.stat(src_path)
                    file_info["size_bytes"] = stat.st_size
                    file_info["size_mb"] = round(stat.st_size / (1024 * 1024), 2)
                except:
                    pass
            
            self.callback(file_info)
            
        except Exception as e:
            print(f"  ⚠️ File monitor error: {e}")


# ═══════════════════════════════════════════════════════════════════════
# Network Traffic Monitor
# ═══════════════════════════════════════════════════════════════════════

class NetworkMonitor:
    """Monitor network connections and data transfer."""
    
    def __init__(self):
        self.last_net_io = psutil.net_io_counters()
        self.last_check = time.time()
        
    def get_active_connections(self):
        """Get list of active network connections."""
        connections = []
        try:
            for conn in psutil.net_connections(kind='inet'):
                if conn.status == 'ESTABLISHED':
                    try:
                        process = psutil.Process(conn.pid) if conn.pid else None
                        connections.append({
                            "local_addr": f"{conn.laddr.ip}:{conn.laddr.port}" if conn.laddr else None,
                            "remote_addr": f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else None,
                            "status": conn.status,
                            "pid": conn.pid,
                            "process": process.name() if process else "unknown",
                        })
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
        except Exception as e:
            print(f"  ⚠️ Connection monitor error: {e}")
        
        return connections
    
    def get_bandwidth_usage(self):
        """Calculate bandwidth usage since last check."""
        current_net_io = psutil.net_io_counters()
        current_time = time.time()
        
        time_delta = current_time - self.last_check
        bytes_sent = current_net_io.bytes_sent - self.last_net_io.bytes_sent
        bytes_recv = current_net_io.bytes_recv - self.last_net_io.bytes_recv
        
        upload_kbps = (bytes_sent * 8) / (time_delta * 1024) if time_delta > 0 else 0
        download_kbps = (bytes_recv * 8) / (time_delta * 1024) if time_delta > 0 else 0
        
        self.last_net_io = current_net_io
        self.last_check = current_time
        
        return {
            "upload_kbps": round(upload_kbps, 2),
            "download_kbps": round(download_kbps, 2),
            "bytes_sent": bytes_sent,
            "bytes_recv": bytes_recv,
            "total_bytes_sent": current_net_io.bytes_sent,
            "total_bytes_recv": current_net_io.bytes_recv,
        }


# ═══════════════════════════════════════════════════════════════════════
# Process Monitor
# ═══════════════════════════════════════════════════════════════════════

class ProcessMonitor:
    """Monitor running processes and detect suspicious activity."""
    
    def __init__(self):
        self.known_processes = set()
        self._update_known_processes()
        
    def _update_known_processes(self):
        """Update list of known processes."""
        try:
            for proc in psutil.process_iter(['pid', 'name']):
                self.known_processes.add(proc.info['pid'])
        except:
            pass
    
    def get_new_processes(self):
        """Detect newly started processes."""
        new_processes = []
        current_pids = set()
        
        try:
            for proc in psutil.process_iter(['pid', 'name', 'username', 'create_time']):
                pid = proc.info['pid']
                current_pids.add(pid)
                
                if pid not in self.known_processes:
                    try:
                        new_processes.append({
                            "pid": pid,
                            "name": proc.info['name'],
                            "username": proc.info.get('username', 'unknown'),
                            "started_at": datetime.fromtimestamp(proc.info['create_time']).isoformat(),
                            "cmdline": ' '.join(proc.cmdline()) if hasattr(proc, 'cmdline') else '',
                        })
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
            
            # Update known processes
            self.known_processes = current_pids
            
        except Exception as e:
            print(f"  ⚠️ Process monitor error: {e}")
        
        return new_processes
    
    def get_top_processes(self, limit=10):
        """Get top processes by CPU and memory usage."""
        processes = []
        
        try:
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    processes.append({
                        "pid": proc.info['pid'],
                        "name": proc.info['name'],
                        "cpu_percent": proc.info['cpu_percent'],
                        "memory_percent": round(proc.info['memory_percent'], 2),
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            
            # Sort by CPU usage
            processes.sort(key=lambda x: x.get('cpu_percent', 0), reverse=True)
            
        except Exception as e:
            print(f"  ⚠️ Process listing error: {e}")
        
        return processes[:limit]


# ═══════════════════════════════════════════════════════════════════════
# USB Data Transfer Tracker
# ═══════════════════════════════════════════════════════════════════════

class USBTransferTracker:
    """Track data written to/read from USB drives."""
    
    def __init__(self):
        self.usb_drives = {}
        self.transfer_stats = defaultdict(lambda: {"read": 0, "written": 0})
        
    def update_usb_drives(self):
        """Detect USB drives and track their I/O."""
        current_drives = {}
        
        try:
            for partition in psutil.disk_partitions():
                # Detect removable drives (USB)
                if 'removable' in partition.opts.lower() or partition.fstype == 'vfat':
                    drive_letter = partition.mountpoint
                    
                    try:
                        io_counters = psutil.disk_io_counters(perdisk=False)
                        current_drives[drive_letter] = {
                            "mountpoint": drive_letter,
                            "fstype": partition.fstype,
                            "device": partition.device,
                        }
                    except:
                        pass
            
            self.usb_drives = current_drives
            
        except Exception as e:
            print(f"  ⚠️ USB transfer tracker error: {e}")
        
        return list(current_drives.values())


# ═══════════════════════════════════════════════════════════════════════
# Main Comprehensive Agent
# ═══════════════════════════════════════════════════════════════════════

def get_machine_info() -> dict:
    """Collect machine identity info."""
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
    """Collect system resource stats."""
    cpu_percent = psutil.cpu_percent(interval=1)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/") if platform.system() != "Windows" else psutil.disk_usage("C:\\")

    return {
        "timestamp": datetime.now().isoformat(),
        "cpu_percent": cpu_percent,
        "ram_total_gb": round(mem.total / (1024**3), 2),
        "ram_used_gb": round(mem.used / (1024**3), 2),
        "ram_percent": mem.percent,
        "disk_total_gb": round(disk.total / (1024**3), 2),
        "disk_used_gb": round(disk.used / (1024**3), 2),
        "disk_percent": disk.percent,
    }


class ComprehensiveAgent:
    """Comprehensive monitoring agent with all features."""

    def __init__(self, server_url: str, interval: int = 15):
        self.server_url = server_url.rstrip("/")
        self.interval = interval
        self.machine_info = get_machine_info()
        self._running = False

        # USB monitor
        self.usb_monitor = get_usb_monitor()
        self.usb_monitor.on_event(self._on_usb_event)
        
        # Network monitor
        self.network_monitor = NetworkMonitor()
        
        # Process monitor
        self.process_monitor = ProcessMonitor()
        
        # USB transfer tracker
        self.usb_transfer_tracker = USBTransferTracker()
        
        # File monitor (if available)
        self.file_observers = []
        self.file_events = []

    def _on_usb_event(self, event):
        """Handle USB insertion/removal events."""
        event_data = event.to_dict()
        print(f"  🔌 USB {event_data.get('event_type', 'EVENT')}: {event_data.get('device_name', 'Unknown')}")
        
        # Send to server immediately
        self._send_event("usb", event_data)
        
        # If USB inserted, start monitoring file operations on it
        if event_data.get('event_type') == 'INSERT' and Observer:
            self._start_file_monitoring(event_data.get('drive_letter'))

    def _start_file_monitoring(self, drive_path):
        """Start monitoring file operations on a specific drive."""
        if not drive_path or not Observer:
            return
            
        try:
            observer = Observer()
            handler = FileTransferMonitor(self._on_file_event)
            observer.schedule(handler, drive_path, recursive=True)
            observer.start()
            self.file_observers.append(observer)
            print(f"  📁 File monitoring started on {drive_path}")
        except Exception as e:
            print(f"  ⚠️ Could not monitor {drive_path}: {e}")

    def _on_file_event(self, file_info):
        """Handle file operation events."""
        print(f"  📄 File {file_info['operation']}: {file_info['filename']}")
        self.file_events.append(file_info)
        
        # Send large file transfers immediately
        if file_info.get('size_mb', 0) > 10:  # Files larger than 10MB
            self._send_event("file_transfer", file_info)

    def _send_event(self, event_type: str, data: dict):
        """Send an event to the server immediately."""
        payload = {
            "type": event_type,
            "machine": self.machine_info,
            "timestamp": datetime.now().isoformat(),
            "data": data,
        }
        
        try:
            endpoint_map = {
                "usb": "/api/agent/usb",
                "file_transfer": "/api/agent/file",
                "process": "/api/agent/process",
                "network": "/api/agent/network",
            }
            
            endpoint = endpoint_map.get(event_type, "/api/agent/event")
            
            resp = requests.post(
                f"{self.server_url}{endpoint}",
                json=payload,
                timeout=5,
            )
            
            if resp.status_code == 200:
                print(f"  ✅ {event_type} event reported")
            else:
                print(f"  ⚠️ Server responded {resp.status_code}")
                
        except requests.ConnectionError:
            print(f"  ⚠️ Cannot reach server")
        except Exception as e:
            print(f"  ⚠️ Send failed: {e}")

    def _send_comprehensive_report(self):
        """Send comprehensive monitoring report to server."""
        try:
            # Collect all monitoring data
            report = {
                "timestamp": datetime.now().isoformat(),
                "machine": self.machine_info,
                "system_stats": get_system_stats(),
                "network": {
                    "connections": self.network_monitor.get_active_connections(),
                    "bandwidth": self.network_monitor.get_bandwidth_usage(),
                },
                "processes": {
                    "new_processes": self.process_monitor.get_new_processes(),
                    "top_processes": self.process_monitor.get_top_processes(),
                },
                "usb_drives": self.usb_transfer_tracker.update_usb_drives(),
                "file_events": self.file_events[-50:],  # Last 50 file events
            }
            
            # Clear file events after sending
            self.file_events = []
            
            # Send to server
            resp = requests.post(
                f"{self.server_url}/api/agent/stats",
                json=report,
                timeout=10,
            )
            
            if resp.status_code != 200:
                print(f"  ⚠️ Report response: {resp.status_code}")
                
        except requests.ConnectionError:
            pass  # Suppress repeated connection errors
        except Exception as e:
            print(f"  ⚠️ Report failed: {e}")

    def start(self):
        """Start comprehensive monitoring."""
        self._running = True

        print(f"\n🕵️  COMPREHENSIVE MONITORING AGENT")
        print(f"═" * 60)
        print(f"   Machine    : {self.machine_info['hostname']} ({self.machine_info['ip']})")
        print(f"   OS         : {self.machine_info['os']} {self.machine_info['os_version']}")
        print(f"   Server     : {self.server_url}")
        print(f"   Interval   : {self.interval}s")
        print(f"═" * 60)
        print(f"   Monitoring:")
        print(f"   ✓ USB Insertion/Removal")
        print(f"   ✓ File Operations {'(active)' if Observer else '(disabled - install watchdog)'}")
        print(f"   ✓ Network Connections")
        print(f"   ✓ Data Transfers")
        print(f"   ✓ Process Activity")
        print(f"   ✓ System Resources")
        print(f"═" * 60)
        print(f"   Press Ctrl+C to stop\n")

        # Start USB monitoring
        self.usb_monitor.start()
        print("  ✅ USB monitor started")

        # Register with server
        self._register()

        # Main monitoring loop
        try:
            while self._running:
                self._send_comprehensive_report()
                time.sleep(self.interval)
        except KeyboardInterrupt:
            print("\n\nShutting down agent...")
            self.stop()

    def _register(self):
        """Register agent with server."""
        payload = {
            "type": "register",
            "machine": self.machine_info,
            "capabilities": [
                "usb_monitoring",
                "file_monitoring" if Observer else None,
                "network_monitoring",
                "process_monitoring",
                "system_stats",
            ],
        }
        
        try:
            resp = requests.post(
                f"{self.server_url}/api/agent/register",
                json=payload,
                timeout=5,
            )
            
            if resp.status_code == 200:
                print(f"  ✅ Registered with server\n")
            else:
                print(f"  ⚠️ Registration failed: {resp.status_code}\n")
                
        except requests.ConnectionError:
            print(f"  ⚠️ Cannot reach server — will retry\n")
        except Exception as e:
            print(f"  ⚠️ Registration error: {e}\n")

    def stop(self):
        """Stop all monitoring."""
        self._running = False
        self.usb_monitor.stop()
        
        # Stop file observers
        for observer in self.file_observers:
            observer.stop()
            observer.join()
        
        print("  Agent stopped.")


# ═══════════════════════════════════════════════════════════════════════
# CLI Entry Point
# ═══════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Comprehensive Monitoring Agent — Insider Threat Detection"
    )
    parser.add_argument(
        "--server",
        required=True,
        help="Monitoring server URL (e.g., http://192.168.1.100:5050 or 192.168.1.100:5050)",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=15,
        help="Reporting interval in seconds (default: 15)",
    )
    
    args = parser.parse_args()

    server_url = args.server
    if not server_url.startswith("http"):
        server_url = f"http://{server_url}"

    agent = ComprehensiveAgent(server_url=server_url, interval=args.interval)
    agent.start()
