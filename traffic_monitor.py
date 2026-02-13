"""
Traffic Monitor — Track per-device bandwidth and data usage on your network.
Uses Scapy packet capture. Must run as Administrator + Npcap installed.

Usage:
    python traffic_monitor.py                # Monitor default interface
    python traffic_monitor.py --duration 60  # Monitor for 60 seconds
"""

import sys
import time
import threading
from datetime import datetime
from collections import defaultdict

try:
    from scapy.all import sniff, IP, TCP, UDP, conf
    conf.verb = 0
except ImportError:
    print("ERROR: Scapy is required. Install with: pip install scapy")
    print("       Also install Npcap from https://npcap.com/")
    sys.exit(1)

from network_scanner import get_local_ip, get_subnet


class TrafficStats:
    """Thread-safe per-IP traffic statistics."""

    def __init__(self):
        self.lock = threading.Lock()
        self.stats: dict[str, dict] = defaultdict(lambda: {
            "bytes_in": 0,
            "bytes_out": 0,
            "packets_in": 0,
            "packets_out": 0,
            "tcp_bytes": 0,
            "udp_bytes": 0,
            "connections": set(),
            "first_seen": None,
            "last_seen": None,
        })
        self.alerts: list[dict] = []
        self._local_ip = get_local_ip()
        self._local_subnet_prefix = ".".join(self._local_ip.split(".")[:3])

        # Alert thresholds
        self.LARGE_TRANSFER_BYTES = 50 * 1024 * 1024  # 50 MB cumulative
        self.HIGH_RATE_PACKETS_PER_SEC = 500

    def _is_local(self, ip: str) -> bool:
        return ip.startswith(self._local_subnet_prefix)

    def process_packet(self, packet):
        """Callback for scapy sniff — runs per captured packet."""
        if not packet.haslayer(IP):
            return

        ip_layer = packet[IP]
        src = ip_layer.src
        dst = ip_layer.dst
        size = len(packet)
        now = datetime.now()

        proto = "other"
        if packet.haslayer(TCP):
            proto = "tcp"
        elif packet.haslayer(UDP):
            proto = "udp"

        with self.lock:
            # Track outbound from local devices
            if self._is_local(src):
                s = self.stats[src]
                s["bytes_out"] += size
                s["packets_out"] += 1
                s["connections"].add(dst)
                if proto == "tcp":
                    s["tcp_bytes"] += size
                elif proto == "udp":
                    s["udp_bytes"] += size
                if s["first_seen"] is None:
                    s["first_seen"] = now
                s["last_seen"] = now

                # Check for large transfer alert
                if s["bytes_out"] > self.LARGE_TRANSFER_BYTES:
                    if not any(
                        a["ip"] == src and a["type"] == "LARGE_UPLOAD"
                        for a in self.alerts
                    ):
                        alert = {
                            "type": "LARGE_UPLOAD",
                            "ip": src,
                            "bytes": s["bytes_out"],
                            "time": now.isoformat(),
                            "message": f"⚠️ {src} uploaded {s['bytes_out'] / (1024*1024):.1f} MB",
                        }
                        self.alerts.append(alert)
                        print(f"\n  🚨 ALERT: {alert['message']}")

            # Track inbound to local devices
            if self._is_local(dst):
                s = self.stats[dst]
                s["bytes_in"] += size
                s["packets_in"] += 1
                if s["first_seen"] is None:
                    s["first_seen"] = now
                s["last_seen"] = now

    def get_summary(self) -> list[dict]:
        """Return a sorted summary of traffic per device."""
        with self.lock:
            summary = []
            for ip, s in self.stats.items():
                total = s["bytes_in"] + s["bytes_out"]
                duration = 0
                if s["first_seen"] and s["last_seen"]:
                    duration = (s["last_seen"] - s["first_seen"]).total_seconds()

                summary.append({
                    "ip": ip,
                    "bytes_in": s["bytes_in"],
                    "bytes_out": s["bytes_out"],
                    "total_bytes": total,
                    "packets_in": s["packets_in"],
                    "packets_out": s["packets_out"],
                    "tcp_bytes": s["tcp_bytes"],
                    "udp_bytes": s["udp_bytes"],
                    "unique_connections": len(s["connections"]),
                    "duration_sec": round(duration, 1),
                    "bandwidth_kbps": round((total / max(duration, 1)) * 8 / 1024, 1),
                    "first_seen": s["first_seen"].isoformat() if s["first_seen"] else "",
                    "last_seen": s["last_seen"].isoformat() if s["last_seen"] else "",
                })

            summary.sort(key=lambda x: x["total_bytes"], reverse=True)
            return summary

    def get_alerts(self) -> list[dict]:
        with self.lock:
            return list(self.alerts)

    def reset(self):
        with self.lock:
            self.stats.clear()
            self.alerts.clear()


class TrafficMonitor:
    """Capture and analyse network traffic in a background thread."""

    def __init__(self):
        self.stats = TrafficStats()
        self._sniff_thread: threading.Thread | None = None
        self._running = False

    def start(self, duration: int = 0):
        """
        Start capturing in background.
        duration=0 means capture indefinitely until stop() is called.
        """
        self._running = True
        self._sniff_thread = threading.Thread(
            target=self._capture,
            args=(duration,),
            daemon=True,
        )
        self._sniff_thread.start()

    def _capture(self, duration: int):
        """Packet capture loop."""
        kwargs = {
            "prn": self.stats.process_packet,
            "store": False,
        }
        if duration > 0:
            kwargs["timeout"] = duration

        try:
            sniff(**kwargs)
        except PermissionError:
            print("\n❌ Permission denied. Run as Administrator!")
        except Exception as e:
            print(f"\n❌ Capture error: {e}")
        finally:
            self._running = False

    def stop(self):
        self._running = False

    @property
    def is_running(self) -> bool:
        return self._running

    def get_summary(self) -> list[dict]:
        return self.stats.get_summary()

    def get_alerts(self) -> list[dict]:
        return self.stats.get_alerts()


def format_bytes(b: int) -> str:
    """Human-readable byte size."""
    for unit in ["B", "KB", "MB", "GB"]:
        if b < 1024:
            return f"{b:.1f} {unit}"
        b /= 1024
    return f"{b:.1f} TB"


def print_summary(summary: list[dict]):
    """Pretty-print traffic summary."""
    print(f"\n{'IP Address':<18} {'Down':<12} {'Up':<12} {'Total':<12} {'Pkts':<10} {'BW (kbps)':<10}")
    print("-" * 80)
    for s in summary:
        print(
            f"{s['ip']:<18} "
            f"{format_bytes(s['bytes_in']):<12} "
            f"{format_bytes(s['bytes_out']):<12} "
            f"{format_bytes(s['total_bytes']):<12} "
            f"{s['packets_in'] + s['packets_out']:<10} "
            f"{s['bandwidth_kbps']:<10}"
        )
    print()


# ── CLI ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Network Traffic Monitor")
    parser.add_argument("--duration", type=int, default=0,
                        help="Capture duration in seconds (0 = indefinite)")
    parser.add_argument("--interval", type=int, default=10,
                        help="Print summary every N seconds")
    args = parser.parse_args()

    local_ip = get_local_ip()
    subnet = get_subnet(local_ip)

    print(f"\n📡 Traffic Monitor")
    print(f"   Local IP : {local_ip}")
    print(f"   Subnet   : {subnet}")
    print(f"   Duration : {'indefinite' if args.duration == 0 else f'{args.duration}s'}")
    print(f"   Summary every {args.interval}s | Press Ctrl+C to stop\n")

    monitor = TrafficMonitor()
    monitor.start(duration=args.duration)

    try:
        while monitor.is_running:
            time.sleep(args.interval)
            summary = monitor.get_summary()
            if summary:
                print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Traffic Summary")
                print_summary(summary)
    except KeyboardInterrupt:
        print("\nStopping capture...")
        monitor.stop()

    # Final summary
    summary = monitor.get_summary()
    if summary:
        print("\n📊 Final Summary")
        print_summary(summary)

    alerts = monitor.get_alerts()
    if alerts:
        print(f"\n🚨 Alerts ({len(alerts)}):")
        for a in alerts:
            print(f"  [{a['time']}] {a['message']}")
