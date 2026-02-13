"""
Network Scanner — Discover all devices on your local network.

Uses TWO methods for maximum reliability:
  1. ARP cache (`arp -a`) — instant, no admin needed, covers ALL interfaces
     including Wi-Fi hotspot, Ethernet, VPN, etc.
  2. Active ARP scan (Scapy) — optional, discovers devices that haven't
     communicated yet. Requires admin + Npcap.

Usage:
    python network_scanner.py                  # Scan using ARP cache
    python network_scanner.py --active         # Also do active Scapy scan
    python network_scanner.py --watch          # Continuous monitoring
"""

import subprocess
import re
import socket
import struct
import platform
import time
import sys
import json
import ipaddress
from datetime import datetime
from collections import OrderedDict

try:
    import psutil
except ImportError:
    psutil = None

# Try to import Scapy (optional — only needed for active scanning)
SCAPY_AVAILABLE = False
try:
    from scapy.all import ARP, Ether, srp, conf
    conf.verb = 0
    SCAPY_AVAILABLE = True
except ImportError:
    pass


# ── OUI Vendor Database ─────────────────────────────────────────────

OUI_DATABASE = {
    "00:50:56": "VMware",
    "00:0C:29": "VMware",
    "00:1A:A0": "Dell",
    "00:1E:C9": "Dell",
    "00:25:B5": "Dell",
    "3C:D9:2B": "HP",
    "00:17:A4": "HP",
    "00:1B:78": "HP",
    "D8:CB:8A": "Micro-Star (MSI)",
    "00:1C:42": "Parallels",
    "08:00:27": "VirtualBox",
    "00:15:5D": "Hyper-V",
    "B8:27:EB": "Raspberry Pi",
    "DC:A6:32": "Raspberry Pi",
    "AC:DE:48": "Apple",
    "00:1B:63": "Apple",
    "F0:18:98": "Apple",
    "3C:22:FB": "Apple",
    "A4:83:E7": "Apple",
    "14:7D:DA": "Samsung",
    "00:1A:8A": "Samsung",
    "5C:3A:45": "Samsung",
    "00:26:5A": "D-Link",
    "00:1E:58": "D-Link",
    "00:1F:33": "Netgear",
    "C0:3F:0E": "Netgear",
    "00:18:E7": "Cameo/TP-Link",
    "50:C7:BF": "TP-Link",
    "EC:08:6B": "TP-Link",
    "00:1A:2B": "Cisco/Linksys",
    "00:1C:10": "Cisco/Linksys",
    "00:50:F2": "Microsoft",
    "00:03:FF": "Microsoft",
    "B4:2E:99": "Lenovo",
    "00:06:1B": "Lenovo",
    "54:EE:75": "Wistron/Acer",
    "00:26:2D": "Wistron/Acer",
    "60:67:20": "Intel",
    "00:1B:21": "Intel",
    "F8:63:3F": "Intel",
    "3C:F0:11": "Intel",
    "34:02:86": "Intel",
    "00:13:E8": "Intel",
    "9C:B6:D0": "Rivet Networks",
    "FC:F8:AE": "Intel",
    "44:38:39": "Cumulus Networks",
    "00:16:3E": "Xen",
}

SKIP_PREFIXES = ("127.", "169.254.", "224.", "255.")


# ── Helpers ──────────────────────────────────────────────────────────

def get_vendor(mac: str) -> str:
    """Look up vendor from MAC address OUI prefix."""
    # Normalize to colon-separated uppercase
    mac_clean = mac.upper().replace("-", ":")
    prefix = mac_clean[:8]
    return OUI_DATABASE.get(prefix, "Unknown")


def normalize_mac(mac: str) -> str:
    """Normalize MAC to uppercase colon-separated format."""
    return mac.strip().upper().replace("-", ":")


def get_local_ip() -> str:
    """Get this machine's local IP address."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


def get_subnet(ip: str, prefix_len: int = 24) -> str:
    """Derive subnet CIDR from an IP address."""
    packed = socket.inet_aton(ip)
    ip_int = struct.unpack("!I", packed)[0]
    mask = (0xFFFFFFFF << (32 - prefix_len)) & 0xFFFFFFFF
    network = ip_int & mask
    network_ip = socket.inet_ntoa(struct.pack("!I", network))
    return f"{network_ip}/{prefix_len}"


def get_all_subnets() -> list[dict]:
    """
    Detect ALL active network interfaces and return their subnets.
    Uses psutil if available, falls back to default route IP.
    """
    subnets = []
    seen_networks = set()

    if psutil is None:
        ip = get_local_ip()
        sub = get_subnet(ip)
        return [{"interface": "default", "ip": ip, "netmask": "255.255.255.0", "subnet": sub}]

    if_stats = psutil.net_if_stats()
    if_addrs = psutil.net_if_addrs()

    for iface_name, addrs in if_addrs.items():
        stats = if_stats.get(iface_name)
        if stats and not stats.isup:
            continue

        for addr in addrs:
            if addr.family != socket.AF_INET:
                continue

            ip = addr.address
            netmask = addr.netmask

            if any(ip.startswith(p) for p in SKIP_PREFIXES):
                continue

            if not netmask:
                netmask = "255.255.255.0"

            try:
                network = ipaddress.IPv4Network(f"{ip}/{netmask}", strict=False)
                subnet_str = str(network)
            except ValueError:
                continue

            if subnet_str in seen_networks:
                continue
            seen_networks.add(subnet_str)

            subnets.append({
                "interface": iface_name,
                "ip": ip,
                "netmask": netmask,
                "subnet": subnet_str,
            })

    if not subnets:
        ip = get_local_ip()
        sub = get_subnet(ip)
        subnets.append({"interface": "default", "ip": ip, "netmask": "255.255.255.0", "subnet": sub})

    return subnets


def get_hostname(ip: str) -> str:
    """Try to resolve hostname for an IP."""
    try:
        return socket.gethostbyaddr(ip)[0]
    except (socket.herror, socket.gaierror):
        return ""


# ── ARP Cache Scanner (primary — works everywhere) ──────────────────

def scan_arp_cache() -> list[dict]:
    """
    Read the OS ARP cache (`arp -a`) to find all known devices.

    This is the PRIMARY discovery method:
      - Works on Windows, Linux, macOS
      - No admin rights needed
      - Covers ALL interfaces (hotspot, Ethernet, Wi-Fi, VPN)
      - Instant results (no network scanning delay)

    Returns a list of dicts: {ip, mac, vendor, hostname, first_seen}
    """
    system = platform.system().lower()
    devices = {}  # keyed by MAC for de-duplication

    if system == "windows":
        try:
            result = subprocess.run(
                ["arp", "-a"],
                capture_output=True, text=True, timeout=10,
            )
            # Windows `arp -a` output groups entries by interface, e.g.:
            #   Interface: 192.168.137.1 --- 0x15
            #     Internet Address      Physical Address      Type
            #     192.168.137.16        f6-7d-35-18-44-18     dynamic
            current_interface_ip = None
            for line in result.stdout.splitlines():
                # Detect interface header
                iface_match = re.match(r"\s*Interface:\s+(\S+)", line)
                if iface_match:
                    current_interface_ip = iface_match.group(1)
                    continue

                # Match device entries
                match = re.search(
                    r"([0-9]+\.[0-9]+\.[0-9]+\.[0-9]+)\s+([a-fA-F0-9-]{17})\s+(\S+)",
                    line,
                )
                if match:
                    ip, mac_raw, entry_type = match.groups()

                    # Skip broadcast/multicast addresses
                    if ip.endswith(".255") or ip.startswith("224."):
                        continue
                    if mac_raw.lower() in ("ff-ff-ff-ff-ff-ff",):
                        continue

                    mac = normalize_mac(mac_raw)

                    # Figure out which subnet this belongs to
                    subnet = ""
                    if current_interface_ip:
                        subnet = get_subnet(current_interface_ip)

                    if mac not in devices:
                        devices[mac] = {
                            "ip": ip,
                            "mac": mac,
                            "vendor": get_vendor(mac),
                            "hostname": get_hostname(ip),
                            "type": entry_type,
                            "subnet": subnet,
                            "first_seen": datetime.now().isoformat(),
                        }

        except Exception as e:
            print(f"  ⚠ ARP cache read failed: {e}")

    elif system in ("linux", "darwin"):
        try:
            if system == "linux":
                cmd = ["ip", "neigh"]
            else:
                cmd = ["arp", "-a"]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)

            for line in result.stdout.splitlines():
                if system == "linux":
                    # ip neigh format: "192.168.1.5 dev wlan0 lladdr aa:bb:cc:dd:ee:ff REACHABLE"
                    parts = line.split()
                    if len(parts) >= 5 and "lladdr" in parts:
                        idx = parts.index("lladdr")
                        ip = parts[0]
                        mac = normalize_mac(parts[idx + 1])
                        state = parts[-1] if len(parts) > idx + 2 else "unknown"
                        if mac not in devices:
                            devices[mac] = {
                                "ip": ip,
                                "mac": mac,
                                "vendor": get_vendor(mac),
                                "hostname": get_hostname(ip),
                                "type": state,
                                "subnet": get_subnet(ip),
                                "first_seen": datetime.now().isoformat(),
                            }
                else:
                    # macOS arp -a: "? (192.168.1.5) at aa:bb:cc:dd:ee:ff on en0 ifscope [ethernet]"
                    match = re.search(
                        r"\(([0-9]+\.[0-9]+\.[0-9]+\.[0-9]+)\)\s+at\s+([a-fA-F0-9:]{17})",
                        line,
                    )
                    if match:
                        ip, mac_raw = match.groups()
                        mac = normalize_mac(mac_raw)
                        if mac not in devices:
                            devices[mac] = {
                                "ip": ip,
                                "mac": mac,
                                "vendor": get_vendor(mac),
                                "hostname": get_hostname(ip),
                                "type": "dynamic",
                                "subnet": get_subnet(ip),
                                "first_seen": datetime.now().isoformat(),
                            }

        except Exception as e:
            print(f"  ⚠ ARP cache read failed: {e}")

    result_list = list(devices.values())
    result_list.sort(key=lambda d: struct.unpack("!I", socket.inet_aton(d["ip"]))[0])
    return result_list


# ── Active ARP Scan (optional — requires Scapy + admin) ─────────────

def scan_network(subnet: str, timeout: int = 3) -> list[dict]:
    """
    Active ARP scan: send ARP requests to every IP in a subnet.
    Requires Scapy + Npcap and admin rights.

    Returns a list of dicts: {ip, mac, vendor, hostname, subnet, first_seen}
    """
    if not SCAPY_AVAILABLE:
        print("  ⚠ Scapy not available — skipping active scan")
        return []

    arp_request = ARP(pdst=subnet)
    broadcast = Ether(dst="ff:ff:ff:ff:ff:ff")
    packet = broadcast / arp_request

    answered, _ = srp(packet, timeout=timeout, retry=1)

    devices = []
    for sent, received in answered:
        mac = normalize_mac(received.hwsrc)
        ip = received.psrc
        devices.append({
            "ip": ip,
            "mac": mac,
            "vendor": get_vendor(mac),
            "hostname": get_hostname(ip),
            "subnet": subnet,
            "first_seen": datetime.now().isoformat(),
        })

    devices.sort(key=lambda d: struct.unpack("!I", socket.inet_aton(d["ip"]))[0])
    return devices


# ── Combined Scanner ─────────────────────────────────────────────────

def scan_all_networks(timeout: int = 3, active_scan: bool = False) -> list[dict]:
    """
    Discover all devices using ARP cache + optional active Scapy scan.

    1. Reads ARP cache (covers ALL interfaces incl. hotspot) — always runs
    2. If active_scan=True and Scapy is available, also does active ARP
       probing on every detected subnet to find quiet devices.

    Returns a merged, de-duplicated list of devices.
    """
    all_devices: dict[str, dict] = {}

    # Step 1: ARP cache (primary — always)
    cache_devices = scan_arp_cache()
    for d in cache_devices:
        all_devices[d["mac"]] = d

    # Step 2: Active Scapy scan (optional)
    if active_scan and SCAPY_AVAILABLE:
        subnets = get_all_subnets()
        for info in subnets:
            subnet = info["subnet"]
            try:
                devices = scan_network(subnet, timeout=timeout)
                for d in devices:
                    if d["mac"] not in all_devices:
                        all_devices[d["mac"]] = d
            except Exception as e:
                print(f"  ⚠ Active scan failed on {subnet}: {e}")

    result = list(all_devices.values())
    result.sort(key=lambda d: struct.unpack("!I", socket.inet_aton(d["ip"]))[0])
    return result


# ── Network Watcher ──────────────────────────────────────────────────

class NetworkWatcher:
    """Continuously scan and track device join/leave events."""

    def __init__(self, subnet: str | None = None, interval: int = 30,
                 scan_all: bool = True, active_scan: bool = False):
        self.subnet = subnet
        self.interval = interval
        self.scan_all = scan_all if subnet is None else False
        self.active_scan = active_scan
        self.known_devices: OrderedDict[str, dict] = OrderedDict()
        self.events: list[dict] = []

    def _do_scan(self) -> list[dict]:
        if self.scan_all:
            return scan_all_networks(active_scan=self.active_scan)
        return scan_network(self.subnet) if SCAPY_AVAILABLE else scan_arp_cache()

    def scan_once(self) -> tuple[list[dict], list[dict], list[dict]]:
        """Run one scan. Returns (all_devices, new_devices, left_devices)."""
        current = self._do_scan()
        current_macs = {d["mac"] for d in current}
        known_macs = set(self.known_devices.keys())

        new_devices = [d for d in current if d["mac"] not in known_macs]
        left_macs = known_macs - current_macs
        left_devices = [self.known_devices[m] for m in left_macs]

        for d in current:
            if d["mac"] not in self.known_devices:
                self.known_devices[d["mac"]] = d
            else:
                self.known_devices[d["mac"]]["ip"] = d["ip"]

        for m in left_macs:
            device = self.known_devices.pop(m)
            device["left_at"] = datetime.now().isoformat()

        now = datetime.now().isoformat()
        for d in new_devices:
            event = {"type": "JOIN", "time": now, **d}
            self.events.append(event)
            print(f"  [+] NEW DEVICE: {d['ip']:>15}  {d['mac']}  {d['vendor']}")

        for d in left_devices:
            event = {"type": "LEAVE", "time": now, **d}
            self.events.append(event)
            print(f"  [-] DEVICE LEFT: {d['ip']:>15}  {d['mac']}  {d['vendor']}")

        return current, new_devices, left_devices

    def watch(self):
        """Loop forever, scanning at the set interval."""
        label = "ALL interfaces" if self.scan_all else self.subnet
        print(f"\n{'='*70}")
        print(f"  Network Watcher — Monitoring {label}")
        print(f"  Scan interval: {self.interval}s | Press Ctrl+C to stop")
        print(f"{'='*70}\n")

        subnets = get_all_subnets()
        print("  Detected interfaces:")
        for s in subnets:
            print(f"    • {s['subnet']:>20}  ({s['interface']}, {s['ip']})")
        print()

        try:
            while True:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Scanning...")
                all_devs, new_devs, left_devs = self.scan_once()
                print(f"  Devices online: {len(all_devs)}")
                if not new_devs and not left_devs:
                    print("  No changes.")
                print()
                time.sleep(self.interval)
        except KeyboardInterrupt:
            print("\nStopped.")

    def get_events_json(self) -> str:
        return json.dumps(self.events, indent=2)


# ── Pretty Print ─────────────────────────────────────────────────────

def print_table(devices: list[dict]):
    """Pretty-print a device table."""
    print(f"\n{'IP Address':<18} {'MAC Address':<20} {'Vendor':<22} {'Hostname':<20} {'Subnet'}")
    print("-" * 100)
    for d in devices:
        print(f"{d['ip']:<18} {d['mac']:<20} {d['vendor']:<22} "
              f"{d.get('hostname', ''):<20} {d.get('subnet', '')}")
    print(f"\nTotal devices found: {len(devices)}\n")


# ── CLI ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    use_active = "--active" in sys.argv

    explicit_subnet = None
    for arg in sys.argv[1:]:
        if arg not in ("--watch", "--active"):
            explicit_subnet = arg
            break

    print(f"\n🔍 Network Scanner")

    subnets = get_all_subnets()
    print(f"   Detected {len(subnets)} active interface(s):")
    for s in subnets:
        print(f"     • {s['subnet']:>20}  ({s['interface']}, IP: {s['ip']})")
    if use_active and SCAPY_AVAILABLE:
        print(f"   Active scanning: ON (Scapy)")
    else:
        print(f"   Mode: ARP cache (passive)")
    print()

    if "--watch" in sys.argv:
        watcher = NetworkWatcher(
            subnet=explicit_subnet, interval=30,
            scan_all=explicit_subnet is None, active_scan=use_active,
        )
        watcher.watch()
    else:
        print("Scanning...\n")
        if explicit_subnet and SCAPY_AVAILABLE:
            devices = scan_network(explicit_subnet)
        else:
            devices = scan_all_networks(active_scan=use_active)
        print_table(devices)
