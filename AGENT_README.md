# Comprehensive Monitoring Agent

A powerful Python monitoring agent for insider threat detection that runs on target computers and reports all activity to a central monitoring server.

## 🎯 What It Monitors

### 1. **USB Device Activity**
- USB insertion and removal events
- Device names and drive letters
- Timestamps of all USB events
- Real-time alerts sent to server

### 2. **File Operations**
- File creation, modification, deletion
- File moves/renames
- File sizes and transfers
- Monitoring on USB drives and sensitive directories
- Automatic detection of large file transfers (>10MB)

### 3. **Network Activity**
- Active network connections (IP:Port)
- Connected processes
- Upload/download bandwidth (Kbps)
- Total data transferred
- Network statistics

### 4. **Process Monitoring**
- New process starts
- Process names and PIDs
- User who started the process
- Command line arguments
- Top CPU and memory consuming processes

### 5. **Data Transfers**
- Data written to USB drives
- Network data transfers
- Large file movements

### 6. **System Resources**
- CPU usage percentage
- RAM usage (total/used/percentage)
- Disk usage (total/used/percentage)
- Real-time system health

## 📦 Installation

### On the Target Computer (Machine to Monitor):

1. **Install Python** (if not already installed):
   - Download from https://python.org
   - Python 3.8 or higher required

2. **Copy these files** to the target computer:
   ```
   comprehensive_agent.py
   usb_monitor.py
   requirements.txt
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

   Or manually install:
   ```bash
   pip install psutil requests watchdog wmi pywin32
   ```

## 🚀 Usage

### Basic Usage

Run on the target machine pointing to your monitoring server:

```bash
python comprehensive_agent.py --server 192.168.1.100:5050
```

Replace `192.168.1.100:5050` with your actual server IP and port.

### Advanced Options

**Custom reporting interval** (default is 15 seconds):
```bash
python comprehensive_agent.py --server 192.168.1.100:5050 --interval 30
```

**With HTTP protocol** (auto-detected if not specified):
```bash
python comprehensive_agent.py --server http://192.168.1.100:5050
```

## 📊 What Gets Reported

### Immediate Alerts (Real-time)
- ✅ USB insertion/removal
- ✅ Large file transfers (>10MB)
- ✅ Suspicious process starts

### Periodic Reports (Every interval)
- System statistics (CPU, RAM, Disk)
- Network bandwidth usage
- Active network connections
- New processes since last report
- Top resource-consuming processes
- USB drives currently connected
- Recent file operations (last 50)

## 🔒 Security & Privacy

### What It Monitors:
- System-level events (USB, processes, network)
- File operations on monitored drives
- Resource usage statistics

### What It Does NOT Monitor:
- Keyboard input (no keylogging)
- Screen content
- Browser history (unless files are modified)
- Passwords or credentials

### Data Transmission:
- All data sent over HTTP to specified server
- Uses standard JSON format
- Connection timeout: 5-10 seconds
- Graceful failure if server unreachable

## 🛠️ Troubleshooting

### "watchdog not installed" Warning
```bash
pip install watchdog
```
Without watchdog, file monitoring is disabled, but all other features work.

### "Cannot reach server"
- Check server IP and port are correct
- Ensure monitoring server is running
- Check firewall settings on both machines
- Verify network connectivity

### "Access Denied" Errors
- Run as Administrator on Windows
- Run with sudo on Linux/Mac
- Some system processes require elevated privileges

### No USB Events Detected
- On Windows: Ensure WMI is working (`pip install wmi pywin32`)
- Check USB permissions
- Try running as Administrator

## 📝 Example Output

```
🕵️  COMPREHENSIVE MONITORING AGENT
════════════════════════════════════════════════════════════
   Machine    : LAPTOP-XYZ (192.168.1.105)
   OS         : Windows 10.0.19045
   Server     : http://192.168.1.100:5050
   Interval   : 15s
════════════════════════════════════════════════════════════
   Monitoring:
   ✓ USB Insertion/Removal
   ✓ File Operations (active)
   ✓ Network Connections
   ✓ Data Transfers
   ✓ Process Activity
   ✓ System Resources
════════════════════════════════════════════════════════════
   Press Ctrl+C to stop

  ✅ USB monitor started
  ✅ Registered with server

  🔌 USB INSERT: Kingston DataTraveler (F:\)
  📁 File monitoring started on F:\
  📄 File created: document.pdf
  ✅ usb event reported
  ...
```

## 🎛️ Server Requirements

The monitoring server must have these endpoints available:

- `POST /api/agent/register` - Agent registration
- `POST /api/agent/usb` - USB events
- `POST /api/agent/file` - File transfer events
- `POST /api/agent/process` - Process events
- `POST /api/agent/network` - Network events
- `POST /api/agent/stats` - Comprehensive reports

## 🔄 Running as a Service

### Windows (Task Scheduler):
1. Open Task Scheduler
2. Create Task → Run whether user is logged on or not
3. Trigger: At startup
4. Action: Start program `python.exe comprehensive_agent.py --server YOUR_SERVER`

### Linux (systemd):
Create `/etc/systemd/system/insider-monitor.service`:
```ini
[Unit]
Description=Insider Threat Monitoring Agent

[Service]
ExecStart=/usr/bin/python3 /path/to/comprehensive_agent.py --server YOUR_SERVER
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable:
```bash
sudo systemctl enable insider-monitor
sudo systemctl start insider-monitor
```

## 📌 Notes

- Requires network connectivity to monitoring server
- Some features require administrator/root privileges
- Disk I/O tracking is approximate
- File monitoring uses system resources (watchdog)
- Agent auto-reconnects if server temporarily unavailable

## 🆘 Support

For issues or questions:
1. Check server is running and accessible
2. Verify all dependencies are installed
3. Run with administrator privileges
4. Check firewall settings
5. Review server logs for connection attempts

## 📜 License

Part of the Insider Fraud Detection system.
