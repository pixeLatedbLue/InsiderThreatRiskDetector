import { useState, useEffect, useCallback } from 'react'
import { motion } from 'framer-motion'
import {
    Shield, Wifi, WifiOff, Usb, Users, AlertTriangle,
    Activity, Server, Scan, Radio, LogOut, RefreshCw,
    ChevronRight, MonitorSmartphone, HardDrive, Cpu, Zap,
    Search, Bell, BarChart3, Trash2
} from 'lucide-react'
import {
    BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
    ResponsiveContainer, PieChart, Pie, Cell, Legend
} from 'recharts'
import api from '../api'
import './Dashboard.css'

const TABS = [
    { id: 'overview', label: 'Overview', icon: Activity },
    { id: 'devices', label: 'Devices', icon: MonitorSmartphone },
    { id: 'traffic', label: 'Traffic', icon: BarChart3 },
    { id: 'usb', label: 'USB Events', icon: Usb },
    { id: 'agents', label: 'Agents', icon: Server },
    { id: 'analytics', label: 'Analytics', icon: HardDrive },
    { id: 'alerts', label: 'Alerts', icon: AlertTriangle },
]

const CHART_COLORS = ['#7c3aed', '#3b82f6', '#06b6d4', '#10b981', '#f59e0b', '#ef4444', '#ec4899', '#8b5cf6']

export default function Dashboard({ user, onLogout }) {
    const [activeTab, setActiveTab] = useState('overview')
    const [summary, setSummary] = useState(null)
    const [devices, setDevices] = useState([])
    const [trafficData, setTrafficData] = useState(null)
    const [usbEvents, setUSBEvents] = useState([])
    const [agents, setAgents] = useState({ registry: {}, stats: {} })
    const [alerts, setAlerts] = useState([])
    const [scanning, setScanning] = useState(false)
    const [autoRefresh, setAutoRefresh] = useState(false)

    const fetchDashboard = useCallback(async () => {
        try {
            const data = await api.dashboard()
            setSummary(data)
        } catch (err) {
            console.error('Dashboard fetch failed:', err)
        }
    }, [])

    const fetchAll = useCallback(async () => {
        fetchDashboard()
        try { const d = await api.getDevices(); setDevices(d.devices || []) } catch { }
        try { const t = await api.getTrafficSummary(); setTrafficData(t) } catch { }
        try { const u = await api.getUSBEvents(); setUSBEvents(u.events || []) } catch { }
        try { const a = await api.getAgents(); setAgents(a) } catch { }
        try { const al = await api.getAlerts(); setAlerts(al.alerts || []) } catch { }
    }, [fetchDashboard])

    useEffect(() => {
        fetchAll()
    }, [fetchAll])

    useEffect(() => {
        if (!autoRefresh) return
        const timer = setInterval(fetchAll, 5000)
        return () => clearInterval(timer)
    }, [autoRefresh, fetchAll])

    const handleScan = async () => {
        setScanning(true)
        try {
            await api.scanNetwork()
            await fetchAll()
        } catch (err) {
            console.error('Scan failed:', err)
        } finally {
            setScanning(false)
        }
    }

    const handleStartTraffic = async () => {
        try { await api.startTraffic(); await fetchAll() } catch { }
    }

    const handleStopTraffic = async () => {
        try { await api.stopTraffic(); await fetchAll() } catch { }
    }

    const handleStartUSB = async () => {
        try { await api.startUSB(); await fetchAll() } catch { }
    }

    const handleClearAlerts = async () => {
        try { await api.clearAlerts(); await fetchAll() } catch { }
    }

    // Vendor chart data
    const vendorData = devices.reduce((acc, d) => {
        const v = d.vendor || 'Unknown'
        acc[v] = (acc[v] || 0) + 1
        return acc
    }, {})
    const vendorChartData = Object.entries(vendorData).map(([name, value]) => ({ name, value }))
        .sort((a, b) => b.value - a.value).slice(0, 8)

    return (
        <motion.div
            className="dashboard"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
        >
            {/* ── Sidebar ── */}
            <aside className="sidebar">
                <div className="sidebar-header">
                    <div className="sidebar-logo">
                        <Shield size={24} />
                    </div>
                    <div className="sidebar-title">
                        <h2>IFD</h2>
                        <span>Monitor</span>
                    </div>
                </div>

                <nav className="sidebar-nav">
                    {TABS.map((tab) => {
                        const Icon = tab.icon
                        const isActive = activeTab === tab.id
                        return (
                            <button
                                key={tab.id}
                                id={`tab-${tab.id}`}
                                className={`nav-item ${isActive ? 'active' : ''}`}
                                onClick={() => setActiveTab(tab.id)}
                            >
                                <div className="nav-icon">
                                    <Icon size={18} />
                                </div>
                                <span>{tab.label}</span>
                                {isActive && <div className="nav-indicator" />}
                                {tab.id === 'alerts' && alerts.length > 0 && (
                                    <span className="nav-badge">{alerts.length}</span>
                                )}
                            </button>
                        )
                    })}
                </nav>

                <div className="sidebar-footer">
                    <div className="user-info">
                        <div className="user-avatar">{user.username[0].toUpperCase()}</div>
                        <div>
                            <p className="user-name">{user.username}</p>
                            <p className="user-role">{user.role}</p>
                        </div>
                    </div>
                    <button className="logout-btn" onClick={onLogout} id="logout-btn">
                        <LogOut size={16} />
                    </button>
                </div>
            </aside>

            {/* ── Main Content ── */}
            <main className="main-content">
                {/* Top bar */}
                <header className="topbar">
                    <div className="topbar-left">
                        <h1 className="page-title">
                            {TABS.find(t => t.id === activeTab)?.label || 'Dashboard'}
                        </h1>
                        {summary && (
                            <span className="ip-badge">
                                <Wifi size={12} /> {summary.local_ip}
                            </span>
                        )}
                    </div>
                    <div className="topbar-actions">
                        <label className="auto-refresh-toggle">
                            <input
                                type="checkbox"
                                checked={autoRefresh}
                                onChange={(e) => setAutoRefresh(e.target.checked)}
                            />
                            <span className="toggle-slider" />
                            <span className="toggle-label">Auto-refresh</span>
                        </label>
                        <button className="action-btn" onClick={fetchAll} id="refresh-btn">
                            <RefreshCw size={16} />
                        </button>
                        <button className="action-btn primary" onClick={handleScan} disabled={scanning} id="scan-btn">
                            <Scan size={16} className={scanning ? 'spin' : ''} />
                            <span>{scanning ? 'Scanning...' : 'Scan Network'}</span>
                        </button>
                    </div>
                </header>

                {/* ── Tab Content ── */}
                <div className="tab-content">
                    {activeTab === 'overview' && (
                        <OverviewTab
                            summary={summary}
                            vendorChartData={vendorChartData}
                            trafficData={trafficData}
                            alerts={alerts}
                            onStartTraffic={handleStartTraffic}
                            onStopTraffic={handleStopTraffic}
                            onStartUSB={handleStartUSB}
                        />
                    )}
                    {activeTab === 'devices' && <DevicesTab devices={devices} />}
                    {activeTab === 'traffic' && (
                        <TrafficTab
                            data={trafficData}
                            onStart={handleStartTraffic}
                            onStop={handleStopTraffic}
                        />
                    )}
                    {activeTab === 'usb' && <USBTab events={usbEvents} onStart={handleStartUSB} />}
                    {activeTab === 'agents' && <AgentsTab data={agents} localIp={summary?.local_ip} />}
                    {activeTab === 'analytics' && (
                        <AnalyticsTab
                            devices={devices}
                            trafficData={trafficData}
                            usbEvents={usbEvents}
                            agents={agents}
                            alerts={alerts}
                            summary={summary}
                            vendorData={vendorChartData}
                        />
                    )}
                    {activeTab === 'alerts' && <AlertsTab alerts={alerts} onClear={handleClearAlerts} />}
                </div>
            </main>
        </motion.div>
    )
}

/* ── Overview Tab ──────────────────────────────────────────────────── */

function OverviewTab({ summary, vendorChartData, trafficData, alerts, onStartTraffic, onStopTraffic, onStartUSB }) {
    if (!summary) return <div className="loading-state"><div className="loader" /></div>

    const metrics = [
        { label: 'Devices Found', value: summary.device_count, icon: MonitorSmartphone, color: '#7c3aed', gradient: 'linear-gradient(135deg, #7c3aed22, #3b82f622)' },
        { label: 'Total Traffic', value: summary.total_traffic_fmt, icon: Activity, color: '#3b82f6', gradient: 'linear-gradient(135deg, #3b82f622, #06b6d422)' },
        { label: 'USB Events', value: summary.usb_count, icon: Usb, color: '#f59e0b', gradient: 'linear-gradient(135deg, #f59e0b22, #ef444422)' },
        { label: 'Remote Agents', value: summary.agent_count, icon: Server, color: '#10b981', gradient: 'linear-gradient(135deg, #10b98122, #06b6d422)' },
    ]

    return (
        <div className="overview">
            {/* Metrics */}
            <div className="metrics-grid">
                {metrics.map((m, i) => {
                    const Icon = m.icon
                    return (
                        <motion.div
                            key={m.label}
                            className="metric-card"
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: i * 0.1 }}
                            style={{ background: m.gradient }}
                        >
                            <div className="metric-icon" style={{ color: m.color }}>
                                <Icon size={22} />
                            </div>
                            <div className="metric-value" style={{ color: m.color }}>
                                {m.value}
                            </div>
                            <div className="metric-label">{m.label}</div>
                        </motion.div>
                    )
                })}
            </div>

            {/* Quick Actions */}
            <div className="section-card">
                <h3 className="section-title">
                    <Zap size={18} />
                    Quick Actions
                </h3>
                <div className="quick-actions">
                    <button
                        className="qa-btn"
                        onClick={summary.traffic_running ? onStopTraffic : onStartTraffic}
                    >
                        {summary.traffic_running ? <WifiOff size={16} /> : <Radio size={16} />}
                        <span>{summary.traffic_running ? 'Stop Traffic' : 'Start Traffic Monitor'}</span>
                    </button>
                    <button className="qa-btn" onClick={onStartUSB}>
                        <Usb size={16} />
                        <span>Start USB Watch</span>
                    </button>
                </div>
            </div>

            <div className="overview-grid">
                {/* Vendor Breakdown */}
                {vendorChartData.length > 0 && (
                    <div className="section-card">
                        <h3 className="section-title">
                            <HardDrive size={18} />
                            Device Vendors
                        </h3>
                        <div className="chart-container">
                            <ResponsiveContainer width="100%" height={250}>
                                <PieChart>
                                    <Pie
                                        data={vendorChartData}
                                        cx="50%"
                                        cy="50%"
                                        outerRadius={90}
                                        innerRadius={50}
                                        paddingAngle={3}
                                        dataKey="value"
                                    >
                                        {vendorChartData.map((_, i) => (
                                            <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                                        ))}
                                    </Pie>
                                    <Tooltip
                                        contentStyle={{
                                            background: 'rgba(17,24,39,0.95)',
                                            border: '1px solid rgba(124,58,237,0.3)',
                                            borderRadius: '8px',
                                            color: '#f1f5f9',
                                        }}
                                    />
                                    <Legend
                                        wrapperStyle={{ fontSize: '0.75rem', color: '#94a3b8' }}
                                    />
                                </PieChart>
                            </ResponsiveContainer>
                        </div>
                    </div>
                )}

                {/* Recent Alerts */}
                <div className="section-card">
                    <h3 className="section-title">
                        <AlertTriangle size={18} />
                        Recent Alerts
                        {alerts.length > 0 && <span className="count-badge">{alerts.length}</span>}
                    </h3>
                    <div className="alert-list">
                        {alerts.slice(0, 5).map((a, i) => (
                            <div key={i} className={`alert-item severity-${a.severity || 'info'}`}>
                                <div className="alert-icon">
                                    {a.severity === 'critical' ? '🔴' : a.severity === 'warning' ? '🟡' : '🔵'}
                                </div>
                                <div className="alert-body">
                                    <span className="alert-type">{a.type}</span>
                                    <span className="alert-msg">{a.message}</span>
                                    <span className="alert-time">{a.time?.slice(0, 19)}</span>
                                </div>
                            </div>
                        ))}
                        {alerts.length === 0 && (
                            <div className="empty-state small">
                                <Shield size={20} />
                                <span>All clear — no alerts</span>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    )
}

/* ── Devices Tab ───────────────────────────────────────────────────── */

function DevicesTab({ devices }) {
    const [search, setSearch] = useState('')
    const filtered = devices.filter(d =>
        (d.ip + d.mac + d.vendor + d.hostname).toLowerCase().includes(search.toLowerCase())
    )

    return (
        <div className="tab-panel">
            <div className="panel-header">
                <h3><MonitorSmartphone size={18} /> Network Devices ({devices.length})</h3>
                <div className="search-box">
                    <Search size={16} />
                    <input
                        placeholder="Search devices..."
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        id="device-search"
                    />
                </div>
            </div>

            {filtered.length > 0 ? (
                <div className="table-wrapper">
                    <table className="data-table">
                        <thead>
                            <tr>
                                <th>Status</th>
                                <th>IP Address</th>
                                <th>MAC Address</th>
                                <th>Vendor</th>
                                <th>Hostname</th>
                                <th>Subnet</th>
                            </tr>
                        </thead>
                        <tbody>
                            {filtered.map((d, i) => (
                                <motion.tr
                                    key={d.mac || i}
                                    initial={{ opacity: 0, x: -10 }}
                                    animate={{ opacity: 1, x: 0 }}
                                    transition={{ delay: i * 0.03 }}
                                >
                                    <td><span className="status-dot online" /></td>
                                    <td className="mono">{d.ip}</td>
                                    <td className="mono muted">{d.mac}</td>
                                    <td>
                                        <span className={`vendor-badge ${d.vendor === 'Unknown' ? 'unknown' : ''}`}>
                                            {d.vendor}
                                        </span>
                                    </td>
                                    <td className="muted">{d.hostname || '—'}</td>
                                    <td className="mono muted">{d.subnet || '—'}</td>
                                </motion.tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            ) : (
                <div className="empty-state">
                    <Scan size={40} />
                    <h4>No devices found</h4>
                    <p>Click "Scan Network" to discover devices on your network.</p>
                </div>
            )}
        </div>
    )
}

/* ── Traffic Tab ───────────────────────────────────────────────────── */

function TrafficTab({ data, onStart, onStop }) {
    const isRunning = data?.running
    const summary = data?.summary || []

    const chartData = summary.slice(0, 10).map(s => ({
        ip: s.ip?.replace(/192\.168\.\d+\./, '..'),
        Downloaded: s.bytes_in || 0,
        Uploaded: s.bytes_out || 0,
    }))

    return (
        <div className="tab-panel">
            <div className="panel-header">
                <h3><BarChart3 size={18} /> Per-Device Data Usage</h3>
                <div className="panel-actions">
                    <button
                        className={`action-btn ${isRunning ? 'danger' : 'success'}`}
                        onClick={isRunning ? onStop : onStart}
                    >
                        {isRunning ? <WifiOff size={16} /> : <Radio size={16} />}
                        <span>{isRunning ? 'Stop' : 'Start'} Capture</span>
                    </button>
                </div>
            </div>

            {summary.length > 0 ? (
                <>
                    <div className="table-wrapper">
                        <table className="data-table">
                            <thead>
                                <tr>
                                    <th>IP</th>
                                    <th>Downloaded</th>
                                    <th>Uploaded</th>
                                    <th>Total</th>
                                    <th>Pkts In</th>
                                    <th>Pkts Out</th>
                                    <th>BW (kbps)</th>
                                    <th>Connections</th>
                                </tr>
                            </thead>
                            <tbody>
                                {summary.map((s, i) => (
                                    <tr key={i}>
                                        <td className="mono">{s.ip}</td>
                                        <td className="text-blue">{s.downloaded_fmt}</td>
                                        <td className="text-red">{s.uploaded_fmt}</td>
                                        <td className="text-purple">{s.total_fmt}</td>
                                        <td>{s.packets_in}</td>
                                        <td>{s.packets_out}</td>
                                        <td>{s.bandwidth_kbps?.toFixed(1)}</td>
                                        <td>{s.unique_connections}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>

                    {chartData.length > 0 && (
                        <div className="section-card" style={{ marginTop: 24 }}>
                            <h3 className="section-title">Top Talkers by Traffic</h3>
                            <div className="chart-container">
                                <ResponsiveContainer width="100%" height={300}>
                                    <BarChart data={chartData}>
                                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                                        <XAxis dataKey="ip" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                                        <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
                                        <Tooltip
                                            contentStyle={{
                                                background: 'rgba(17,24,39,0.95)',
                                                border: '1px solid rgba(124,58,237,0.3)',
                                                borderRadius: '8px',
                                                color: '#f1f5f9',
                                            }}
                                        />
                                        <Bar dataKey="Downloaded" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                                        <Bar dataKey="Uploaded" fill="#ef4444" radius={[4, 4, 0, 0]} />
                                    </BarChart>
                                </ResponsiveContainer>
                            </div>
                        </div>
                    )}

                    {data?.alerts?.length > 0 && (
                        <div className="section-card" style={{ marginTop: 24 }}>
                            <h3 className="section-title text-red">⚠️ Traffic Alerts ({data.alerts.length})</h3>
                            {data.alerts.map((a, i) => (
                                <div key={i} className="alert-item severity-critical">
                                    <span className="alert-type">{a.type}</span>
                                    <span className="alert-msg">{a.message}</span>
                                </div>
                            ))}
                        </div>
                    )}
                </>
            ) : (
                <div className="empty-state">
                    <Radio size={40} />
                    <h4>{isRunning ? 'Capturing traffic...' : 'Traffic Monitor Not Running'}</h4>
                    <p>{isRunning ? 'Data will appear shortly.' : 'Start capture to see data usage per device.'}</p>
                </div>
            )}
        </div>
    )
}

/* ── USB Tab ───────────────────────────────────────────────────────── */

function USBTab({ events, onStart }) {
    return (
        <div className="tab-panel">
            <div className="panel-header">
                <h3><Usb size={18} /> USB Insertion & Removal Events</h3>
                <button className="action-btn success" onClick={onStart}>
                    <Usb size={16} />
                    <span>Start USB Watch</span>
                </button>
            </div>

            {events.length > 0 ? (
                <div className="table-wrapper">
                    <table className="data-table">
                        <thead>
                            <tr>
                                <th>Time</th>
                                <th>Event</th>
                                <th>Device Name</th>
                                <th>Drive</th>
                                <th>Source</th>
                            </tr>
                        </thead>
                        <tbody>
                            {events.map((e, i) => (
                                <tr key={i} className={e.event_type === 'INSERT' ? 'row-warning' : ''}>
                                    <td className="mono muted">{e.timestamp?.slice(0, 19)}</td>
                                    <td>
                                        <span className={`event-badge ${e.event_type === 'INSERT' ? 'insert' : 'remove'}`}>
                                            {e.event_type}
                                        </span>
                                    </td>
                                    <td>{e.device_name || '—'}</td>
                                    <td className="mono">{e.drive_letter || '—'}</td>
                                    <td className="muted">{e.source || 'Local'}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            ) : (
                <div className="empty-state">
                    <Usb size={40} />
                    <h4>No USB events yet</h4>
                    <p>Start USB Watch and plug in a device to see events.</p>
                </div>
            )}
        </div>
    )
}

/* ── Agents Tab ────────────────────────────────────────────────────── */

function AgentsTab({ data, localIp }) {
    const { registry = {}, stats = {} } = data

    return (
        <div className="tab-panel">
            <div className="panel-header">
                <h3><Server size={18} /> Remote Agent Status</h3>
            </div>

            <div className="info-banner">
                <span>To monitor another laptop, run on that machine:</span>
                <code>python agent_client.py --server {localIp || '0.0.0.0'}:5050</code>
            </div>

            {Object.keys(registry).length > 0 ? (
                <div className="agents-grid">
                    {Object.entries(registry).map(([hostname, info]) => {
                        const s = stats[hostname]
                        return (
                            <div key={hostname} className="agent-card">
                                <div className="agent-header">
                                    <div className="agent-icon">
                                        <Cpu size={20} />
                                    </div>
                                    <div>
                                        <h4>{hostname}</h4>
                                        <span className="mono muted">{info.ip || 'N/A'}</span>
                                    </div>
                                    <span className="status-dot online" style={{ marginLeft: 'auto' }} />
                                </div>
                                <div className="agent-details">
                                    <div className="detail-row">
                                        <span>OS</span>
                                        <span>{info.os} {info.os_version?.slice(0, 20)}</span>
                                    </div>
                                    <div className="detail-row">
                                        <span>Registered</span>
                                        <span>{info.registered_at?.slice(0, 19)}</span>
                                    </div>
                                    <div className="detail-row">
                                        <span>Last Seen</span>
                                        <span>{info.last_seen?.slice(0, 19)}</span>
                                    </div>
                                </div>
                                {s && (
                                    <div className="agent-metrics">
                                        <div className="agent-metric">
                                            <div className="am-value">{s.cpu_percent}%</div>
                                            <div className="am-label">CPU</div>
                                            <div className="am-bar">
                                                <div className="am-fill" style={{ width: `${s.cpu_percent}%`, background: '#7c3aed' }} />
                                            </div>
                                        </div>
                                        <div className="agent-metric">
                                            <div className="am-value">{s.ram_percent}%</div>
                                            <div className="am-label">RAM</div>
                                            <div className="am-bar">
                                                <div className="am-fill" style={{ width: `${s.ram_percent}%`, background: '#3b82f6' }} />
                                            </div>
                                        </div>
                                        <div className="agent-metric">
                                            <div className="am-value">{s.disk_percent}%</div>
                                            <div className="am-label">Disk</div>
                                            <div className="am-bar">
                                                <div className="am-fill" style={{ width: `${s.disk_percent}%`, background: '#10b981' }} />
                                            </div>
                                        </div>
                                    </div>
                                )}
                            </div>
                        )
                    })}
                </div>
            ) : (
                <div className="empty-state">
                    <Server size={40} />
                    <h4>No remote agents connected</h4>
                    <p>Deploy agent_client.py on target machines to start monitoring.</p>
                </div>
            )}
        </div>
    )
}

/* ── Alerts Tab ────────────────────────────────────────────────────── */

function AlertsTab({ alerts, onClear }) {
    return (
        <div className="tab-panel">
            <div className="panel-header">
                <h3><AlertTriangle size={18} /> Security Alerts ({alerts.length})</h3>
                {alerts.length > 0 && (
                    <button className="action-btn danger" onClick={onClear} id="clear-alerts-btn">
                        <Trash2 size={16} />
                        <span>Clear All</span>
                    </button>
                )}
            </div>

            {alerts.length > 0 ? (
                <div className="alert-list full">
                    {alerts.map((a, i) => (
                        <motion.div
                            key={i}
                            className={`alert-item severity-${a.severity || 'info'}`}
                            initial={{ opacity: 0, x: -10 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: i * 0.05 }}
                        >
                            <div className="alert-icon">
                                {a.severity === 'critical' ? '🔴' : a.severity === 'warning' ? '🟡' : '🔵'}
                            </div>
                            <div className="alert-body">
                                <span className="alert-type">{a.type}</span>
                                <span className="alert-msg">{a.message}</span>
                                <span className="alert-time">{a.time?.slice(0, 19)}</span>
                            </div>
                        </motion.div>
                    ))}
                </div>
            ) : (
                <div className="empty-state">
                    <Shield size={40} className="text-green" />
                    <h4 className="text-green">All Clear!</h4>
                    <p>No security alerts detected.</p>
                </div>
            )}
        </div>
    )
}

/* ── Analytics Tab ─────────────────────────────────────────────────── */

function AnalyticsTab({ devices, trafficData, usbEvents, agents, alerts, summary, vendorData }) {
    // System stats calculations
    const totalDevices = devices.length
    const totalUSBEvents = usbEvents.length
    const totalAgents = Object.keys(agents.registry || {}).length
    const totalAlerts = alerts.length
    const totalTraffic = trafficData?.total_traffic || 0

    // USB activity by type
    const usbInsertions = usbEvents.filter(e => e.event_type === 'INSERT').length
    const usbRemovals = usbEvents.filter(e => e.event_type === 'REMOVE').length

    const usbActivityData = [
        { name: 'Insertions', value: usbInsertions },
        { name: 'Removals', value: usbRemovals },
    ]

    // Alert severity breakdown
    const alertsByType = alerts.reduce((acc, a) => {
        const severity = a.severity || 'info'
        acc[severity] = (acc[severity] || 0) + 1
        return acc
    }, {})

    const alertSeverityData = [
        { name: 'Critical', value: alertsByType.critical || 0, color: '#ef4444' },
        { name: 'Warning', value: alertsByType.warning || 0, color: '#f59e0b' },
        { name: 'Info', value: alertsByType.info || 0, color: '#3b82f6' },
    ]

    // Network activity metrics
    const networkMetrics = [
        { label: 'Total Devices', value: totalDevices, icon: MonitorSmartphone, color: '#7c3aed' },
        { label: 'Remote Agents', value: totalAgents, icon: Server, color: '#10b981' },
        { label: 'USB Events', value: totalUSBEvents, icon: Usb, color: '#f59e0b' },
        { label: 'Alerts Raised', value: totalAlerts, icon: AlertTriangle, color: '#ef4444' },
    ]

    return (
        <div className="tab-panel">
            <div className="panel-header">
                <h3><HardDrive size={18} /> System Analytics</h3>
            </div>

            {/* Network Activity Metrics */}
            <div className="section-card">
                <h3 className="section-title">
                    <BarChart3 size={18} />
                    System Activity Summary
                </h3>
                <div className="metrics-grid">
                    {networkMetrics.map((m, i) => {
                        const Icon = m.icon
                        return (
                            <motion.div
                                key={m.label}
                                className="metric-card"
                                initial={{ opacity: 0, y: 20 }}
                                animate={{ opacity: 1, y: 0 }}
                                transition={{ delay: i * 0.1 }}
                                style={{ background: `linear-gradient(135deg, ${m.color}22, transparent)` }}
                            >
                                <div className="metric-icon" style={{ color: m.color }}>
                                    <Icon size={22} />
                                </div>
                                <div className="metric-value" style={{ color: m.color }}>
                                    {m.value}
                                </div>
                                <div className="metric-label">{m.label}</div>
                            </motion.div>
                        )
                    })}
                </div>
            </div>

            <div className="overview-grid">
                {/* Alert Severity Breakdown */}
                {alertSeverityData.some(d => d.value > 0) && (
                    <div className="section-card">
                        <h3 className="section-title">
                            <AlertTriangle size={18} />
                            Alert Severity Breakdown
                        </h3>
                        <div className="chart-container">
                            <ResponsiveContainer width="100%" height={250}>
                                <PieChart>
                                    <Pie
                                        data={alertSeverityData.filter(d => d.value > 0)}
                                        cx="50%"
                                        cy="50%"
                                        outerRadius={90}
                                        innerRadius={50}
                                        paddingAngle={3}
                                        dataKey="value"
                                    >
                                        {alertSeverityData.map((entry, index) => (
                                            <Cell key={`cell-${index}`} fill={entry.color} />
                                        ))}
                                    </Pie>
                                    <Tooltip
                                        contentStyle={{
                                            background: 'rgba(17,24,39,0.95)',
                                            border: '1px solid rgba(124,58,237,0.3)',
                                            borderRadius: '8px',
                                            color: '#f1f5f9',
                                        }}
                                    />
                                    <Legend
                                        wrapperStyle={{ fontSize: '0.75rem', color: '#94a3b8' }}
                                    />
                                </PieChart>
                            </ResponsiveContainer>
                        </div>
                    </div>
                )}

                {/* USB Activity */}
                {usbActivityData.some(d => d.value > 0) && (
                    <div className="section-card">
                        <h3 className="section-title">
                            <Usb size={18} />
                            USB Activity Distribution
                        </h3>
                        <div className="chart-container">
                            <ResponsiveContainer width="100%" height={250}>
                                <BarChart data={usbActivityData}>
                                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                                    <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                                    <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
                                    <Tooltip
                                        contentStyle={{
                                            background: 'rgba(17,24,39,0.95)',
                                            border: '1px solid rgba(124,58,237,0.3)',
                                            borderRadius: '8px',
                                            color: '#f1f5f9',
                                        }}
                                    />
                                    <Bar dataKey="value" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                                </BarChart>
                            </ResponsiveContainer>
                        </div>
                    </div>
                )}

                {/* Data Usage per Device */}
                {trafficData?.summary && trafficData.summary.length > 0 && (
                    <div className="section-card">
                        <h3 className="section-title">
                            <Activity size={18} />
                            Data Usage per Device
                        </h3>
                        <div className="chart-container">
                            <ResponsiveContainer width="100%" height={300}>
                                <BarChart data={trafficData.summary.slice(0, 10).map(s => ({
                                    ip: s.ip?.replace(/192\.168\.\d+\./, '..') || s.ip,
                                    Downloaded: s.bytes_in || 0,
                                    Uploaded: s.bytes_out || 0,
                                }))}>
                                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                                    <XAxis
                                        dataKey="ip"
                                        tick={{ fill: '#94a3b8', fontSize: 11 }}
                                        angle={-15}
                                        textAnchor="end"
                                        height={60}
                                    />
                                    <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
                                    <Tooltip
                                        contentStyle={{
                                            background: 'rgba(17,24,39,0.95)',
                                            border: '1px solid rgba(124,58,237,0.3)',
                                            borderRadius: '8px',
                                            color: '#f1f5f9',
                                        }}
                                        formatter={(value) => {
                                            // Format bytes to readable units
                                            if (value < 1024) return `${value} B`;
                                            if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`;
                                            if (value < 1024 * 1024 * 1024) return `${(value / (1024 * 1024)).toFixed(1)} MB`;
                                            return `${(value / (1024 * 1024 * 1024)).toFixed(2)} GB`;
                                        }}
                                    />
                                    <Legend
                                        wrapperStyle={{ fontSize: '0.75rem', color: '#94a3b8' }}
                                    />
                                    <Bar dataKey="Downloaded" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                                    <Bar dataKey="Uploaded" fill="#ef4444" radius={[4, 4, 0, 0]} />
                                </BarChart>
                            </ResponsiveContainer>
                        </div>
                    </div>
                )}
            </div>

            {/* Vendor Distribution */}
            {vendorData && vendorData.length > 0 && (
                <div className="section-card">
                    <h3 className="section-title">
                        <HardDrive size={18} />
                        Device Vendor Distribution
                    </h3>
                    <div className="chart-container">
                        <ResponsiveContainer width="100%" height={300}>
                            <BarChart data={vendorData}>
                                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                                <XAxis
                                    dataKey="name"
                                    tick={{ fill: '#94a3b8', fontSize: 11 }}
                                    angle={-45}
                                    textAnchor="end"
                                    height={80}
                                />
                                <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
                                <Tooltip
                                    contentStyle={{
                                        background: 'rgba(17,24,39,0.95)',
                                        border: '1px solid rgba(124,58,237,0.3)',
                                        borderRadius: '8px',
                                        color: '#f1f5f9',
                                    }}
                                />
                                <Bar dataKey="value" fill="#7c3aed" radius={[4, 4, 0, 0]} />
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                </div>
            )}

            {/* System Information */}
            <div className="section-card">
                <h3 className="section-title">
                    <Shield size={18} />
                    System Information
                </h3>
                <div className="info-banner" style={{ marginTop: '12px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 0', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                        <span style={{ color: '#94a3b8' }}>Local IP Address</span>
                        <code style={{ color: '#7c3aed' }}>{summary?.local_ip || 'N/A'}</code>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 0', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                        <span style={{ color: '#94a3b8' }}>Last Network Scan</span>
                        <span style={{ color: '#f1f5f9', fontFamily: 'var(--font-mono)', fontSize: '0.75rem' }}>
                            {summary?.last_scan_time?.slice(0, 19) || 'Never'}
                        </span>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 0', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                        <span style={{ color: '#94a3b8' }}>Traffic Monitoring</span>
                        <span style={{
                            color: summary?.traffic_running ? '#10b981' : '#ef4444',
                            fontWeight: '600',
                            fontSize: '0.8rem'
                        }}>
                            {summary?.traffic_running ? '● Active' : '○ Inactive'}
                        </span>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 0' }}>
                        <span style={{ color: '#94a3b8' }}>Total Network Traffic</span>
                        <code style={{ color: '#3b82f6' }}>{summary?.total_traffic_fmt || '0 B'}</code>
                    </div>
                </div>
            </div>
        </div>
    )
}
