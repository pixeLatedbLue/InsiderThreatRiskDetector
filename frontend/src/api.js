const API_BASE = 'http://localhost:5050'

async function request(url, options = {}) {
    const resp = await fetch(`${API_BASE}${url}`, {
        headers: { 'Content-Type': 'application/json', ...options.headers },
        ...options,
    })
    const data = await resp.json()
    if (!resp.ok) throw { status: resp.status, ...data }
    return data
}

export const api = {
    // Auth
    login: (username, password) =>
        request('/api/auth/login', {
            method: 'POST',
            body: JSON.stringify({ username, password }),
        }),

    // Dashboard summary
    dashboard: () => request('/api/dashboard'),

    // Network
    scanNetwork: () => request('/api/network/scan', { method: 'POST' }),
    getDevices: () => request('/api/network/devices'),
    getSubnets: () => request('/api/network/subnets'),

    // Traffic
    startTraffic: () => request('/api/traffic/start', { method: 'POST' }),
    stopTraffic: () => request('/api/traffic/stop', { method: 'POST' }),
    getTrafficSummary: () => request('/api/traffic/summary'),

    // USB
    startUSB: () => request('/api/usb/start', { method: 'POST' }),
    getUSBEvents: () => request('/api/usb/events'),
    getUSBDevices: () => request('/api/usb/devices'),

    // Agents
    getAgents: () => request('/api/agents'),

    // Alerts
    getAlerts: () => request('/api/alerts'),
    clearAlerts: () => request('/api/alerts/clear', { method: 'POST' }),
}

export default api
