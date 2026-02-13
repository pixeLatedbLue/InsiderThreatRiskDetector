"""
Monitor Dashboard — Streamlit-based real-time monitoring dashboard.
Combines network scanning, traffic monitoring, USB detection, and remote agent reports.

Usage:
    streamlit run monitor_dashboard.py

Must be run as Administrator for network scanning and traffic capture.
"""

import sys
import time
import json
import threading
from datetime import datetime
from collections import defaultdict

import streamlit as st
import pandas as pd
import numpy as np

# Flask server for receiving agent reports (runs in background)
from flask import Flask, request as flask_request, jsonify

# Local modules
from network_scanner import (
    scan_network, scan_all_networks, scan_arp_cache,
    get_local_ip, get_subnet, get_all_subnets, NetworkWatcher,
)
from traffic_monitor import TrafficMonitor, format_bytes
from usb_monitor import get_usb_monitor

# ── Page Config ──────────────────────────────────────────────────────

st.set_page_config(
    page_title="🛡️ Insider Fraud Detection — Network Monitor",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ───────────────────────────────────────────────────────

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    .stApp {
        font-family: 'Inter', sans-serif;
    }

    .metric-card {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border: 1px solid rgba(100, 100, 255, 0.15);
        border-radius: 16px;
        padding: 20px 24px;
        text-align: center;
        box-shadow: 0 4px 24px rgba(0, 0, 0, 0.3);
    }

    .metric-value {
        font-size: 2.4rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
    }

    .metric-label {
        font-size: 0.85rem;
        color: #a0aec0;
        text-transform: uppercase;
        letter-spacing: 1.2px;
        margin-top: 4px;
    }

    .alert-card {
        background: linear-gradient(135deg, #2d1b1b 0%, #1a1a2e 100%);
        border-left: 4px solid #e53e3e;
        border-radius: 8px;
        padding: 12px 16px;
        margin: 8px 0;
    }

    .alert-card.warning {
        border-left-color: #ecc94b;
    }

    .alert-card.info {
        border-left-color: #4299e1;
    }

    .device-online {
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 50%;
        background: #48bb78;
        box-shadow: 0 0 8px rgba(72, 187, 120, 0.6);
        margin-right: 8px;
    }

    .device-offline {
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 50%;
        background: #e53e3e;
        margin-right: 8px;
    }

    .section-header {
        font-size: 1.1rem;
        font-weight: 600;
        color: #e2e8f0;
        margin-bottom: 16px;
        padding-bottom: 8px;
        border-bottom: 2px solid rgba(100, 100, 255, 0.2);
    }

    div[data-testid="stMetric"] {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border: 1px solid rgba(100, 100, 255, 0.12);
        border-radius: 12px;
        padding: 16px;
    }
</style>
""", unsafe_allow_html=True)


# ── Session State Init ───────────────────────────────────────────────

def init_state():
    """Initialize all session state variables."""
    defaults = {
        "local_ip": get_local_ip(),
        "subnet": get_subnet(get_local_ip()),
        "devices": [],
        "last_scan_time": None,
        "traffic_monitor": None,
        "traffic_running": False,
        "usb_monitor": None,
        "usb_events": [],
        "agent_reports": {},          # hostname -> latest stats
        "agent_usb_events": [],       # USB events from remote agents
        "agent_registry": {},         # hostname -> machine info
        "alerts": [],
        "flask_started": False,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


init_state()


# ── Flask API Server (Background Thread) ─────────────────────────────

flask_app = Flask(__name__)
flask_app.config["PROPAGATE_EXCEPTIONS"] = False

# Shared data for agent reports (thread-safe via Flask's request handling)
_agent_data = {
    "registry": {},
    "stats": {},
    "usb_events": [],
}
_agent_lock = threading.Lock()


@flask_app.route("/api/agent/register", methods=["POST"])
def agent_register():
    data = flask_request.get_json(silent=True) or {}
    machine = data.get("machine", {})
    hostname = machine.get("hostname", "unknown")
    with _agent_lock:
        _agent_data["registry"][hostname] = {
            **machine,
            "registered_at": datetime.now().isoformat(),
            "last_seen": datetime.now().isoformat(),
        }
    return jsonify({"status": "ok"})


@flask_app.route("/api/agent/stats", methods=["POST"])
def agent_stats():
    data = flask_request.get_json(silent=True) or {}
    machine = data.get("machine", {})
    hostname = machine.get("hostname", "unknown")
    with _agent_lock:
        _agent_data["stats"][hostname] = {
            **data.get("stats", {}),
            "machine": machine,
        }
        if hostname in _agent_data["registry"]:
            _agent_data["registry"][hostname]["last_seen"] = datetime.now().isoformat()
    return jsonify({"status": "ok"})


@flask_app.route("/api/agent/usb", methods=["POST"])
def agent_usb():
    data = flask_request.get_json(silent=True) or {}
    machine = data.get("machine", {})
    event = data.get("event", {})
    hostname = machine.get("hostname", "unknown")
    with _agent_lock:
        _agent_data["usb_events"].append({
            "hostname": hostname,
            "ip": machine.get("ip", ""),
            **event,
        })
    return jsonify({"status": "ok"})


@flask_app.route("/api/status", methods=["GET"])
def api_status():
    with _agent_lock:
        return jsonify({
            "agents": len(_agent_data["registry"]),
            "usb_events": len(_agent_data["usb_events"]),
        })


def start_flask_server(port: int = 5050):
    """Run Flask in a daemon thread."""
    import logging
    log = logging.getLogger("werkzeug")
    log.setLevel(logging.ERROR)
    flask_app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)


def ensure_flask_running():
    """Start the Flask server if not already running."""
    if not st.session_state.flask_started:
        t = threading.Thread(target=start_flask_server, daemon=True)
        t.start()
        st.session_state.flask_started = True


# ── Helper Functions ─────────────────────────────────────────────────

def run_scan():
    """Scan the network and update state."""
    try:
        devices = scan_all_networks(timeout=3)
        st.session_state.devices = devices
        st.session_state.last_scan_time = datetime.now()

        # Check for new unknown devices
        for d in devices:
            if d["vendor"] == "Unknown":
                alert = {
                    "type": "NEW_UNKNOWN_DEVICE",
                    "time": datetime.now().isoformat(),
                    "ip": d["ip"],
                    "mac": d["mac"],
                    "message": f"Unknown device detected: {d['ip']} ({d['mac']})",
                    "severity": "warning",
                }
                if not any(
                    a.get("mac") == d["mac"] and a["type"] == "NEW_UNKNOWN_DEVICE"
                    for a in st.session_state.alerts
                ):
                    st.session_state.alerts.append(alert)

        return devices
    except Exception as e:
        st.error(f"Scan failed: {e}. Make sure you're running as Administrator.")
        return []


def start_traffic_monitoring():
    """Start the background traffic monitor."""
    if st.session_state.traffic_monitor is None:
        monitor = TrafficMonitor()
        monitor.start()
        st.session_state.traffic_monitor = monitor
        st.session_state.traffic_running = True


def stop_traffic_monitoring():
    if st.session_state.traffic_monitor:
        st.session_state.traffic_monitor.stop()
        st.session_state.traffic_running = False


def start_usb_monitoring():
    """Start USB monitor."""
    if st.session_state.usb_monitor is None:
        monitor = get_usb_monitor()
        monitor.on_event(lambda e: st.session_state.usb_events.append(e.to_dict()))
        monitor.start()
        st.session_state.usb_monitor = monitor


def get_agent_data() -> dict:
    """Thread-safe read of agent data."""
    with _agent_lock:
        return {
            "registry": dict(_agent_data["registry"]),
            "stats": dict(_agent_data["stats"]),
            "usb_events": list(_agent_data["usb_events"]),
        }


# ── Sidebar ──────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## ⚙️ Controls")

    st.markdown(f"**Local IP:** `{st.session_state.local_ip}`")
    st.session_state.subnet = st.text_input(
        "Subnet to scan",
        value=st.session_state.subnet,
    )

    st.divider()

    # Network Scanner
    st.markdown("### 🔍 Network Scanner")
    if st.button("🔎 Scan Network", use_container_width=True, type="primary"):
        with st.spinner("Scanning network..."):
            run_scan()

    if st.session_state.last_scan_time:
        st.caption(f"Last scan: {st.session_state.last_scan_time.strftime('%H:%M:%S')}")

    st.divider()

    # Traffic Monitor
    st.markdown("### 📡 Traffic Monitor")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("▶️ Start", use_container_width=True,
                      disabled=st.session_state.traffic_running):
            start_traffic_monitoring()
            st.rerun()
    with col2:
        if st.button("⏹️ Stop", use_container_width=True,
                      disabled=not st.session_state.traffic_running):
            stop_traffic_monitoring()
            st.rerun()

    if st.session_state.traffic_running:
        st.success("Capturing traffic...")
    else:
        st.info("Traffic capture stopped")

    st.divider()

    # USB Monitor
    st.markdown("### 🔌 USB Monitor")
    if st.button("Start USB Watch", use_container_width=True):
        start_usb_monitoring()
        st.success("USB monitoring active!")

    st.divider()

    # Auto-refresh
    auto_refresh = st.checkbox("Auto-refresh (5s)", value=False)
    if auto_refresh:
        time.sleep(5)
        st.rerun()


# ── Main Content ─────────────────────────────────────────────────────

# Start Flask server for agent reports
ensure_flask_running()

st.markdown("# 🛡️ Insider Fraud Detection — Network Monitor")

# Show all detected subnets
try:
    detected_subnets = get_all_subnets()
    subnet_list = ", ".join(f"`{s['subnet']}`" for s in detected_subnets)
except Exception:
    subnet_list = f"`{st.session_state.subnet}`"
st.caption(f"Monitoring subnets: {subnet_list} | Agent server on port **5050**")

# Top metrics
agent_data = get_agent_data()
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Devices Found", len(st.session_state.devices))
with col2:
    total_traffic = 0
    if st.session_state.traffic_monitor:
        for s in st.session_state.traffic_monitor.get_summary():
            total_traffic += s["total_bytes"]
    st.metric("Total Traffic", format_bytes(total_traffic))
with col3:
    usb_count = len(st.session_state.usb_events) + len(agent_data["usb_events"])
    st.metric("USB Events", usb_count)
with col4:
    st.metric("Remote Agents", len(agent_data["registry"]))

st.divider()

# ── Tabs ─────────────────────────────────────────────────────────────

tab_devices, tab_traffic, tab_usb, tab_agents, tab_alerts = st.tabs([
    "🖥️ Devices",
    "📡 Traffic",
    "🔌 USB Events",
    "🕵️ Remote Agents",
    "🚨 Alerts",
])

# ── Devices Tab ──────────────────────────────────────────────────────

with tab_devices:
    st.markdown('<p class="section-header">Network Devices</p>', unsafe_allow_html=True)

    if st.session_state.devices:
        df = pd.DataFrame(st.session_state.devices)
        display_cols = ["ip", "mac", "vendor", "hostname", "subnet"]
        available = [c for c in display_cols if c in df.columns]
        df_display = df[available].copy()
        col_names = {"ip": "IP Address", "mac": "MAC Address", "vendor": "Vendor", "hostname": "Hostname", "subnet": "Subnet"}
        df_display.columns = [col_names[c] for c in available]

        st.dataframe(
            df_display,
            use_container_width=True,
            hide_index=True,
            column_config={
                "IP Address": st.column_config.TextColumn(width="medium"),
                "MAC Address": st.column_config.TextColumn(width="medium"),
                "Vendor": st.column_config.TextColumn(width="medium"),
                "Hostname": st.column_config.TextColumn(width="large"),
            },
        )

        # Vendor breakdown chart
        if "vendor" in df.columns:
            vendor_counts = df["vendor"].value_counts()
            st.bar_chart(vendor_counts, color="#667eea")
    else:
        st.info("No devices found yet. Click **Scan Network** in the sidebar.")

# ── Traffic Tab ──────────────────────────────────────────────────────

with tab_traffic:
    st.markdown('<p class="section-header">Per-Device Data Usage</p>', unsafe_allow_html=True)

    if st.session_state.traffic_monitor:
        summary = st.session_state.traffic_monitor.get_summary()
        if summary:
            df_traffic = pd.DataFrame(summary)

            # Format for display
            df_show = df_traffic[["ip", "bytes_in", "bytes_out", "total_bytes",
                                   "packets_in", "packets_out", "bandwidth_kbps",
                                   "unique_connections"]].copy()
            df_show.columns = [
                "IP", "Downloaded", "Uploaded", "Total",
                "Pkts In", "Pkts Out", "BW (kbps)", "Connections"
            ]

            # Human-readable bytes
            for col in ["Downloaded", "Uploaded", "Total"]:
                df_show[col] = df_show[col].apply(format_bytes)

            st.dataframe(df_show, use_container_width=True, hide_index=True)

            # Bar chart: top talkers
            st.subheader("Top Talkers by Total Traffic")
            chart_data = df_traffic.head(10).set_index("ip")[["bytes_in", "bytes_out"]]
            chart_data.columns = ["Downloaded", "Uploaded"]
            st.bar_chart(chart_data, color=["#667eea", "#e53e3e"])

            # Alerts from traffic monitor
            traffic_alerts = st.session_state.traffic_monitor.get_alerts()
            if traffic_alerts:
                st.warning(f"⚠️ {len(traffic_alerts)} traffic alert(s) detected!")
                for a in traffic_alerts:
                    st.markdown(
                        f'<div class="alert-card">'
                        f'<strong>{a["type"]}</strong> — {a["message"]}<br>'
                        f'<small>{a["time"]}</small></div>',
                        unsafe_allow_html=True,
                    )
        else:
            st.info("Capturing traffic... data will appear here shortly.")
    else:
        st.info("Start **Traffic Monitor** from the sidebar to see data usage per device.")

# ── USB Events Tab ───────────────────────────────────────────────────

with tab_usb:
    st.markdown('<p class="section-header">USB Insertion & Removal Events</p>', unsafe_allow_html=True)

    # Combine local + remote USB events
    all_usb = []

    # Local events
    for e in st.session_state.usb_events:
        all_usb.append({**e, "source": "Local"})

    # Remote agent events
    for e in agent_data["usb_events"]:
        all_usb.append({**e, "source": f"Agent: {e.get('hostname', 'unknown')}"})

    if all_usb:
        df_usb = pd.DataFrame(all_usb)
        display_cols = ["timestamp", "event_type", "device_name", "drive_letter", "source"]
        available = [c for c in display_cols if c in df_usb.columns]
        st.dataframe(
            df_usb[available],
            use_container_width=True,
            hide_index=True,
        )

        # Highlight insertions
        insertions = [e for e in all_usb if e.get("event_type") == "INSERT"]
        if insertions:
            st.warning(f"🔌 {len(insertions)} USB insertion(s) detected!")
    else:
        st.info("No USB events yet. Start **USB Watch** from the sidebar and plug in a device.")

    # List currently connected USB devices
    if st.button("📎 List Current USB Devices"):
        try:
            usb_mon = get_usb_monitor()
            devices = usb_mon.list_usb_devices()
            if devices:
                st.dataframe(pd.DataFrame(devices), use_container_width=True, hide_index=True)
            else:
                st.info("No removable USB devices currently connected.")
        except Exception as e:
            st.error(f"Error listing USB devices: {e}")

# ── Remote Agents Tab ────────────────────────────────────────────────

with tab_agents:
    st.markdown('<p class="section-header">Remote Agent Status</p>', unsafe_allow_html=True)

    st.info(
        "To monitor another laptop, copy `agent_client.py`, `usb_monitor.py`, and "
        f"`requirements.txt` to that machine and run:\n\n"
        f"```\npython agent_client.py --server {st.session_state.local_ip}:5050\n```"
    )

    registry = agent_data["registry"]
    stats = agent_data["stats"]

    if registry:
        for hostname, info in registry.items():
            with st.expander(f"🖥️ {hostname} ({info.get('ip', 'N/A')})", expanded=True):
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.markdown(f"**OS:** {info.get('os', '')} {info.get('os_version', '')}")
                    st.markdown(f"**Registered:** {info.get('registered_at', '')[:19]}")
                with col2:
                    st.markdown(f"**Last seen:** {info.get('last_seen', '')[:19]}")
                    st.markdown(f"**Processor:** {info.get('processor', 'N/A')}")

                # Show stats if available
                if hostname in stats:
                    s = stats[hostname]
                    with col3:
                        st.metric("CPU", f"{s.get('cpu_percent', 0)}%")
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        st.metric("RAM", f"{s.get('ram_percent', 0)}%")
                    with c2:
                        st.metric("Disk", f"{s.get('disk_percent', 0)}%")
                    with c3:
                        net_sent = s.get("net_bytes_sent", 0)
                        st.metric("Net Sent", format_bytes(net_sent))
    else:
        st.markdown("*No remote agents connected yet.*")

# ── Alerts Tab ───────────────────────────────────────────────────────

with tab_alerts:
    st.markdown('<p class="section-header">Security Alerts</p>', unsafe_allow_html=True)

    all_alerts = list(st.session_state.alerts)

    # Add traffic alerts
    if st.session_state.traffic_monitor:
        for a in st.session_state.traffic_monitor.get_alerts():
            all_alerts.append({**a, "severity": "critical"})

    # Add USB insertion alerts
    for e in all_usb:
        if e.get("event_type") == "INSERT":
            all_alerts.append({
                "type": "USB_INSERT",
                "time": e.get("timestamp", ""),
                "message": f"USB device inserted: {e.get('device_name', 'Unknown')} "
                           f"at {e.get('drive_letter', '')} [{e.get('source', 'Local')}]",
                "severity": "warning",
            })

    if all_alerts:
        # Sort by time descending
        all_alerts.sort(key=lambda a: a.get("time", ""), reverse=True)

        for a in all_alerts:
            severity = a.get("severity", "info")
            icon = {"critical": "🔴", "warning": "🟡", "info": "🔵"}.get(severity, "⚪")
            st.markdown(
                f'<div class="alert-card {severity}">'
                f'{icon} <strong>{a.get("type", "ALERT")}</strong> — {a.get("message", "")}<br>'
                f'<small>{a.get("time", "")}</small></div>',
                unsafe_allow_html=True,
            )

        if st.button("🗑️ Clear Alerts"):
            st.session_state.alerts.clear()
            st.rerun()
    else:
        st.success("✅ No alerts — all clear!")

# ── Footer ───────────────────────────────────────────────────────────

st.divider()
st.caption(
    f"🛡️ Insider Fraud Detection | "
    f"Local IP: {st.session_state.local_ip} | "
    f"Agent Server: 0.0.0.0:5050 | "
    f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
)
