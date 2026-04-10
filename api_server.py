"""
REST API Server for the Insider Fraud Detection React frontend.

Wraps network_scanner, traffic_monitor, usb_monitor and remote-agent
registry into JSON endpoints.

Usage:
    python api_server.py
    python api_server.py --port 5050
"""

import sys
import time
import json
import threading
from datetime import datetime
from collections import defaultdict

from flask import Flask, request as flask_request, jsonify
from flask_cors import CORS

# Local modules
from network_scanner import (
    scan_network, scan_all_networks, scan_arp_cache,
    get_local_ip, get_subnet, get_all_subnets, NetworkWatcher,
)
from traffic_monitor import TrafficMonitor, format_bytes
from Employee_Monitoring_Install.usb_monitor import get_usb_monitor

# ── App Setup ────────────────────────────────────────────────────────

app = Flask(__name__)
CORS(app)  # Allow React dev server
app.config["PROPAGATE_EXCEPTIONS"] = False

# ── Shared State ─────────────────────────────────────────────────────

_state_lock = threading.Lock()

_state = {
    "local_ip": get_local_ip(),
    "subnet": get_subnet(get_local_ip()),
    "devices": [],
    "last_scan_time": None,
    "traffic_running": False,
    "usb_events": [],
    "alerts": [],
    # Remote agent data
    "agent_registry": {},
    "agent_stats": {},
    "agent_usb_events": [],
}

_traffic_monitor: TrafficMonitor | None = None
_usb_monitor = None

# ── Auth ─────────────────────────────────────────────────────────────

VALID_USERS = {
    "admin": "admin123",
    "security": "fraud@2026",
    "analyst": "detect!99",
}


@app.route("/api/auth/login", methods=["POST"])
def login():
    """Simple auth (no JWT for quick demo)."""
    data = flask_request.get_json(silent=True) or {}
    username = data.get("username", "")
    password = data.get("password", "")
    if VALID_USERS.get(username) == password:
        return jsonify({
            "success": True,
            "user": {
                "username": username,
                "role": "admin" if username == "admin" else "analyst",
            },
        })
    return jsonify({"success": False, "error": "Invalid credentials"}), 401


# ── Network Scanner ──────────────────────────────────────────────────

@app.route("/api/network/scan", methods=["POST"])
def network_scan():
    """Trigger a network scan and return results."""
    global _state
    try:
        devices = scan_all_networks(timeout=3)
        with _state_lock:
            _state["devices"] = devices
            _state["last_scan_time"] = datetime.now().isoformat()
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
                        for a in _state["alerts"]
                    ):
                        _state["alerts"].append(alert)
        return jsonify({"success": True, "devices": devices, "count": len(devices)})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/network/devices", methods=["GET"])
def network_devices():
    """Get last scan results."""
    with _state_lock:
        return jsonify({
            "devices": _state["devices"],
            "last_scan_time": _state["last_scan_time"],
            "local_ip": _state["local_ip"],
        })


@app.route("/api/network/subnets", methods=["GET"])
def network_subnets():
    try:
        subnets = get_all_subnets()
        return jsonify({"subnets": subnets})
    except Exception:
        return jsonify({"subnets": [{"subnet": _state["subnet"]}]})


# ── Traffic Monitor ──────────────────────────────────────────────────

@app.route("/api/traffic/start", methods=["POST"])
def traffic_start():
    global _traffic_monitor
    if _traffic_monitor is None or not _traffic_monitor.is_running():
        _traffic_monitor = TrafficMonitor()
        _traffic_monitor.start()
        with _state_lock:
            _state["traffic_running"] = True
        return jsonify({"success": True, "message": "Traffic monitoring started"})
    return jsonify({"success": True, "message": "Already running"})


@app.route("/api/traffic/stop", methods=["POST"])
def traffic_stop():
    global _traffic_monitor
    if _traffic_monitor:
        _traffic_monitor.stop()
        with _state_lock:
            _state["traffic_running"] = False
    return jsonify({"success": True})


@app.route("/api/traffic/summary", methods=["GET"])
def traffic_summary():
    global _traffic_monitor
    if _traffic_monitor:
        summary = _traffic_monitor.get_summary()
        alerts = _traffic_monitor.get_alerts()
        # Format bytes for display
        formatted = []
        for s in summary:
            formatted.append({
                **s,
                "downloaded_fmt": format_bytes(s.get("bytes_in", 0)),
                "uploaded_fmt": format_bytes(s.get("bytes_out", 0)),
                "total_fmt": format_bytes(s.get("total_bytes", 0)),
            })
        total = sum(s.get("total_bytes", 0) for s in summary)
        return jsonify({
            "summary": formatted,
            "alerts": alerts,
            "total_traffic": total,
            "total_traffic_fmt": format_bytes(total),
            "running": True,
        })
    return jsonify({"summary": [], "alerts": [], "total_traffic": 0,
                    "total_traffic_fmt": "0 B", "running": False})


# ── USB Monitor ──────────────────────────────────────────────────────

@app.route("/api/usb/start", methods=["POST"])
def usb_start():
    global _usb_monitor
    if _usb_monitor is None:
        _usb_monitor = get_usb_monitor()
        _usb_monitor.on_event(lambda e: _on_local_usb(e))
        _usb_monitor.start()
    return jsonify({"success": True})


def _on_local_usb(event):
    ev = event.to_dict()
    with _state_lock:
        _state["usb_events"].append({**ev, "source": "Local"})
        _state["alerts"].append({
            "type": "USB_INSERT" if ev.get("event_type") == "INSERT" else "USB_REMOVE",
            "time": ev.get("timestamp", datetime.now().isoformat()),
            "message": f"USB {ev.get('event_type','?')}: {ev.get('device_name','Unknown')} "
                       f"at {ev.get('drive_letter','')} [Local]",
            "severity": "warning",
        })


@app.route("/api/usb/events", methods=["GET"])
def usb_events():
    with _state_lock:
        combined = list(_state["usb_events"])
        for e in _state["agent_usb_events"]:
            combined.append({**e, "source": f"Agent: {e.get('hostname', 'unknown')}"})
    return jsonify({"events": combined})


@app.route("/api/usb/devices", methods=["GET"])
def usb_list():
    try:
        monitor = get_usb_monitor()
        devices = monitor.list_usb_devices()
        return jsonify({"devices": devices})
    except Exception as e:
        return jsonify({"devices": [], "error": str(e)})


# ── Remote Agents ────────────────────────────────────────────────────

@app.route("/api/agent/register", methods=["POST"])
def agent_register():
    data = flask_request.get_json(silent=True) or {}
    machine = data.get("machine", {})
    hostname = machine.get("hostname", "unknown")
    with _state_lock:
        _state["agent_registry"][hostname] = {
            **machine,
            "registered_at": datetime.now().isoformat(),
            "last_seen": datetime.now().isoformat(),
        }
    return jsonify({"status": "ok"})


@app.route("/api/agent/stats", methods=["POST"])
def agent_stats():
    data = flask_request.get_json(silent=True) or {}
    machine = data.get("machine", {})
    hostname = machine.get("hostname", "unknown")
    with _state_lock:
        _state["agent_stats"][hostname] = {
            **data.get("stats", {}),
            "machine": machine,
        }
        if hostname in _state["agent_registry"]:
            _state["agent_registry"][hostname]["last_seen"] = datetime.now().isoformat()
    return jsonify({"status": "ok"})


@app.route("/api/agent/usb", methods=["POST"])
def agent_usb():
    data = flask_request.get_json(silent=True) or {}
    machine = data.get("machine", {})
    event = data.get("event", {})
    hostname = machine.get("hostname", "unknown")
    with _state_lock:
        _state["agent_usb_events"].append({
            "hostname": hostname,
            "ip": machine.get("ip", ""),
            **event,
        })
    return jsonify({"status": "ok"})



@app.route("/api/agents", methods=["GET"])
def agents_list():
    with _state_lock:
        return jsonify({
            "registry": _state["agent_registry"],
            "stats": _state["agent_stats"],
        })


@app.route("/api/agent/enhanced", methods=["POST"])
def agent_enhanced_report():
    """Handle enhanced agent reports and log to master CSV"""
    data = flask_request.get_json(silent=True) or {}
    machine = data.get("machine", {})
    hostname = machine.get("hostname", "unknown")
    
    # Update state
    with _state_lock:
        _state["agent_stats"][hostname] = {
            "last_seen": datetime.now().isoformat(),
            **data
        }
        if hostname in _state["agent_registry"]:
            _state["agent_registry"][hostname]["last_seen"] = datetime.now().isoformat()
            
    # Log to Master CSV
    try:
        import csv
        import os
        
        csv_file = "master_activity_log.csv"
        file_exists = os.path.isfile(csv_file)
        
        headers = [
            "timestamp", "hostname", "ip",
            "sensitive_files_accessed", "external_emails", "attachments_sent", 
            "bcc_in_email", "usb_insertions", "files_accessed", "avg_email_size", 
            "total_emails", "N", "C", "A", "O", "E"
        ]
        
        row = {
            "timestamp": datetime.now().isoformat(),
            "hostname": hostname,
            "ip": machine.get("ip", "unknown"),
            "sensitive_files_accessed": data.get("sensitive_files_accessed", 0),
            "external_emails": data.get("external_emails", 0),
            "attachments_sent": data.get("attachments_sent", 0),
            "bcc_in_email": data.get("bcc_in_email", 0),
            "usb_insertions": data.get("usb_insertions", 0),
            "files_accessed": data.get("files_accessed", 0),
            "avg_email_size": data.get("avg_email_size", 0),
            "total_emails": data.get("total_emails", 0),
            "N": data.get("N", 0),
            "C": data.get("C", 0),
            "A": data.get("A", 0),
            "O": data.get("O", 0),
            "E": data.get("E", 0),
        }
        
        with open(csv_file, mode='a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            if not file_exists:
                writer.writeheader()
            writer.writerow(row)
            
    except Exception as e:
        print(f"Error writing to master log: {e}")
        
    return jsonify({"status": "ok"})


# ── Alerts ───────────────────────────────────────────────────────────

@app.route("/api/alerts", methods=["GET"])
def alerts_list():
    with _state_lock:
        all_alerts = list(_state["alerts"])
    # Add traffic alerts
    global _traffic_monitor
    if _traffic_monitor:
        for a in _traffic_monitor.get_alerts():
            all_alerts.append({**a, "severity": "critical"})
    all_alerts.sort(key=lambda a: a.get("time", ""), reverse=True)
    return jsonify({"alerts": all_alerts})


@app.route("/api/alerts/clear", methods=["POST"])
def alerts_clear():
    with _state_lock:
        _state["alerts"].clear()
    return jsonify({"success": True})


# ── Dashboard Summary ────────────────────────────────────────────────

@app.route("/api/dashboard", methods=["GET"])
def dashboard_summary():
    """Single endpoint returning all dashboard data."""
    global _traffic_monitor
    with _state_lock:
        device_count = len(_state["devices"])
        usb_count = len(_state["usb_events"]) + len(_state["agent_usb_events"])
        agent_count = len(_state["agent_registry"])
        local_ip = _state["local_ip"]
        last_scan = _state["last_scan_time"]
        traffic_running = _state["traffic_running"]
        alerts = list(_state["alerts"])

    total_traffic = 0
    total_traffic_fmt = "0 B"
    if _traffic_monitor:
        for s in _traffic_monitor.get_summary():
            total_traffic += s.get("total_bytes", 0)
        total_traffic_fmt = format_bytes(total_traffic)

    return jsonify({
        "device_count": device_count,
        "total_traffic": total_traffic,
        "total_traffic_fmt": total_traffic_fmt,
        "usb_count": usb_count,
        "agent_count": agent_count,
        "local_ip": local_ip,
        "last_scan_time": last_scan,
        "traffic_running": traffic_running,
        "alert_count": len(alerts),
    })


@app.route("/api/status", methods=["GET"])
def api_status():
    with _state_lock:
        return jsonify({
            "status": "ok",
            "agents": len(_state["agent_registry"]),
            "usb_events": len(_state["usb_events"]),
        })


# ── Main ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=5050)
    args = parser.parse_args()

    print(f"\n🛡️  Insider Fraud Detection — API Server")
    print(f"   Local IP : {_state['local_ip']}")
    print(f"   Port     : {args.port}")
    print(f"   CORS     : enabled (development mode)")
    print(f"   Press Ctrl+C to stop\n")

    app.run(host="0.0.0.0", port=args.port, debug=False, use_reloader=False)
