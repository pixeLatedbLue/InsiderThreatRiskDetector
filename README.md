<<<<<<< HEAD
# 🛡️ Insider Fraud Detection System

A comprehensive network security monitoring system with real-time threat detection, device tracking, and analytics capabilities.

## 🚀 Features

### Core Capabilities
- **🔐 Multi-User Authentication** - Secure login with role-based access control
- **📡 Network Device Scanning** - Automatic discovery and tracking of network devices
- **📊 Real-Time Traffic Monitoring** - Track bandwidth usage and network traffic per device
- **💾 USB Event Tracking** - Monitor USB device insertions and removals
- **🖥️ Remote Agent Monitoring** - Track multiple machines across your network
- **⚠️ Security Alerts** - Real-time alerts for suspicious activity
- **📈 Advanced Analytics** - Comprehensive data visualization and insights

### Dashboard Tabs
1. **Overview** - Quick summary with key metrics and recent alerts
2. **Devices** - Detailed list of all discovered network devices
3. **Traffic** - Per-device bandwidth usage and traffic analysis
4. **USB Events** - History of USB insertion/removal events
5. **Agents** - Status of remote monitoring agents
6. **Analytics** ✨ *NEW* - Deep insights with charts and system statistics
7. **Alerts** - Security alerts and threat notifications

## 📦 Installation

### Prerequisites
- Python 3.8+
- Node.js 16+
- npm or yarn

### Backend Setup
```bash
# Install Python dependencies
pip install -r requirements.txt

# Start the API server
python api_server.py
```

The backend server will start on `http://localhost:5050`

### Frontend Setup
```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

The frontend will be available at `http://localhost:5173`

## 🔑 Login Credentials

### Default Accounts

| Username | Password | Role | Access Level |
|----------|----------|------|--------------|
| `admin` | `admin123` | Administrator | Full system access |
| `security` | `fraud@2026` | Analyst | View & analyze data |
| `analyst` | `detect!99` | Analyst | View & analyze data |

⚠️ **Security Note**: Change these default passwords before deploying to production!

## 🎯 Quick Start Guide

1. **Start the Backend**
   ```bash
   python api_server.py
   ```

2. **Start the Frontend** (in a new terminal)
   ```bash
   cd frontend
   npm run dev
   ```

3. **Access the Dashboard**
   - Open your browser to `http://localhost:5173`
   - Login with any of the credentials above
   - Start exploring!

4. **First Steps**
   - Click "Scan Network" to discover devices
   - Start the Traffic Monitor to see bandwidth usage
   - Start USB Watch to track USB events

## 🛠️ Technology Stack

### Backend
- **Flask** - REST API server
- **Flask-CORS** - Cross-origin resource sharing
- **Scapy** - Network packet analysis
- **psutil** - System and process monitoring
- **WMI** (Windows) - USB device monitoring

### Frontend
- **React** - UI framework
- **Vite** - Build tool and dev server
- **Framer Motion** - Smooth animations
- **Recharts** - Data visualization
- **Lucide React** - Modern icon library

## 📊 New Analytics Features

The new **Analytics Tab** provides:

### System Activity Summary
- Total devices discovered
- Active remote agents
- USB events logged
- Security alerts raised

### Visual Analytics
- **Alert Severity Breakdown** - Pie chart showing critical, warning, and info alerts
- **USB Activity Distribution** - Bar chart of insertions vs removals
- **Device Vendor Distribution** - Bar chart showing device manufacturers

### System Information Panel
- Local IP address
- Last network scan timestamp
- Traffic monitoring status
- Total network traffic statistics

## 🔧 Configuration

### Changing Credentials
Edit `api_server.py` (lines 59-63):
```python
VALID_USERS = {
    "admin": "your_new_password",
    "security": "your_new_password",
    "analyst": "your_new_password",
}
```

### Port Configuration
```bash
# Change API server port
python api_server.py --port 8080

# Frontend: Edit vite.config.js to change dev server port
```

## 📁 Project Structure

```
Insider Fraud Detection/
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Dashboard.jsx      # Main dashboard (with Analytics tab)
│   │   │   ├── LoginPage.jsx      # Login interface
│   │   │   └── TransitionScreen.jsx
│   │   ├── App.jsx                # Main app routing
│   │   ├── api.js                 # API client
│   │   └── index.css              # Global styles
│   └── package.json
├── api_server.py                   # REST API backend
├── network_scanner.py              # Network scanning logic
├── traffic_monitor.py              # Traffic analysis
├── usb_monitor.py                  # USB event tracking
├── agent_client.py                 # Remote agent
├── main.py                         # ML-based detection (legacy)
├── requirements.txt                # Python dependencies
└── LOGIN_CREDENTIALS.txt           # Login details reference
```

## 🔒 Security Features

- **Authentication** - User login required for all dashboard access
- **Unknown Device Detection** - Alerts for unrecognized devices
- **Traffic Anomaly Detection** - Flags unusual bandwidth usage
- **USB Event Logging** - Complete audit trail of USB activity
- **Remote Agent Monitoring** - Track activity across multiple machines

## 🌐 Remote Agent Deployment

Monitor additional machines by deploying agents:

```bash
# On the remote machine
python agent_client.py --server <main-server-ip>:5050
```

The agent will:
- Register with the main server
- Send system statistics (CPU, RAM, Disk)
- Forward USB events
- Maintain heartbeat connection

## 📝 API Endpoints

### Authentication
- `POST /api/auth/login` - User login

### Network
- `POST /api/network/scan` - Trigger network scan
- `GET /api/network/devices` - Get discovered devices
- `GET /api/network/subnets` - Get available subnets

### Traffic
- `POST /api/traffic/start` - Start traffic monitoring
- `POST /api/traffic/stop` - Stop traffic monitoring
- `GET /api/traffic/summary` - Get traffic statistics

### USB
- `POST /api/usb/start` - Start USB monitoring
- `GET /api/usb/events` - Get USB event history
- `GET /api/usb/devices` - List current USB devices

### Agents
- `GET /api/agents` - Get remote agent status
- `POST /api/agent/register` - Agent registration
- `POST /api/agent/stats` - Agent statistics update
- `POST /api/agent/usb` - Agent USB event

### Alerts
- `GET /api/alerts` - Get all alerts
- `POST /api/alerts/clear` - Clear all alerts

### Dashboard
- `GET /api/dashboard` - Get dashboard summary

## 🎨 UI/UX Highlights

- **Premium Dark Theme** - Modern, professional design
- **Smooth Animations** - Powered by Framer Motion
- **Responsive Charts** - Interactive data visualization
- **Real-time Updates** - Auto-refresh capability
- **Glassmorphic Effects** - Modern backdrop blur styling
- **Gradient Accents** - Purple/blue theme with vibrant highlights

## 🐛 Troubleshooting

### Backend won't start
- Ensure Python 3.8+ is installed
- Check if port 5050 is available
- Install all requirements: `pip install -r requirements.txt`

### Frontend won't connect to backend
- Verify backend is running on port 5050
- Check CORS settings in `api_server.py`
- Ensure `API_BASE` in `api.js` points to correct URL

### Network scan returns no devices
- Run as administrator/sudo (required for network scanning)
- Check firewall settings
- Verify network connectivity

## 📄 License

This project is for educational and internal use only. Ensure compliance with your organization's security policies before deployment.

## 🤝 Contributing

This is a monitoring tool for internal use. Modifications should be reviewed by security personnel before deployment.

---

**Version**: 2.0.0  
**Last Updated**: 2026-02-13  
**Dashboard Enhancement**: Added comprehensive Analytics tab with advanced visualizations
=======
# Explainable Insider Threat Detection (EITD) System

## Overview
The **Explainable Insider Threat Detection (EITD) System** is a behavior-based security solution designed to detect and explain abnormal employee email activity. By leveraging unsupervised machine learning and blockchain technology, it provides a tamper-proof and transparent auditing mechanism for organizational security.

## Core Features
- **Behavioral Analytics**: Aggregates raw email logs into daily behavioral features (e.g., external email ratio, BCC usage, after-hours activity).
- **AI-Powered Anomaly Detection**: Uses **Isolation Forest** to identify suspicious patterns without requiring labeled data.
- **Explainable AI (XAI)**: Integrates **SHAP** to provide clear reasons why a user was flagged (e.g., "300% spike in attachment size").
- **Blockchain Auditing**: Hashes and stores flagged logs on-chain when risk scores cross a threshold, ensuring data integrity and preventing "trail covering" by insiders or admins.
- **Interactive Dashboard**: Real-time risk scoring, behavior trends, and explanation panels.

## Technical Architecture
1. **Data Pipeline**: Python-based feature engineering (Pandas).
2. **Machine Learning**: Scikit-learn (Isolation Forest), SHAP for explainability.
3. **Backend**: FastAPI for high-performance API endpoints.
4. **Frontend**: React.js for a modern, responsive security dashboard.
5. **Blockchain**: Solidity/Web3.js (or similar) for tamper-proof logging of alerts.

## Problem Statement
Traditional security systems often miss insider threats because they focus on external perimeter defense. Insiders have legitimate access, making their malicious actions (data exfiltration, unauthorized sharing) hard to distinguish from normal work. EITD solves this by learning "normal" behavior and flagging deviations.

## Why Blockchain?
To ensure that even if an attacker (or a compromised administrator) gains control over the logs or the dashboard, they cannot delete or alter the history of flagged incidents. The on-chain hash serves as an immutable source of truth for forensic audits.
>>>>>>> bd2325733891a8c84ac095a28209b2d2f211c86b
