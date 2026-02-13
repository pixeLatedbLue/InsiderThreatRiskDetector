import { useState } from 'react'
import { motion } from 'framer-motion'
import { Shield, Eye, EyeOff, Lock, User, AlertCircle } from 'lucide-react'
import api from '../api'
import './LoginPage.css'

export default function LoginPage({ onLogin }) {
    const [username, setUsername] = useState('')
    const [password, setPassword] = useState('')
    const [showPassword, setShowPassword] = useState(false)
    const [error, setError] = useState('')
    const [loading, setLoading] = useState(false)

    const handleSubmit = async (e) => {
        e.preventDefault()
        if (!username || !password) {
            setError('Please fill in all fields')
            return
        }
        setLoading(true)
        setError('')

        try {
            const data = await api.login(username, password)
            if (data.success) {
                onLogin(data.user)
            }
        } catch (err) {
            setError(err?.error || 'Invalid credentials. Try again.')
        } finally {
            setLoading(false)
        }
    }

    return (
        <motion.div
            className="login-page"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0, scale: 0.95 }}
            transition={{ duration: 0.5 }}
        >
            {/* Animated background */}
            <div className="login-bg">
                <div className="bg-orb bg-orb-1" />
                <div className="bg-orb bg-orb-2" />
                <div className="bg-orb bg-orb-3" />
                <div className="grid-overlay" />
                <div className="scan-line" />
            </div>

            {/* Floating particles */}
            <div className="particles">
                {Array.from({ length: 30 }).map((_, i) => (
                    <div
                        key={i}
                        className="particle"
                        style={{
                            left: `${Math.random() * 100}%`,
                            top: `${Math.random() * 100}%`,
                            animationDelay: `${Math.random() * 5}s`,
                            animationDuration: `${3 + Math.random() * 4}s`,
                            width: `${2 + Math.random() * 3}px`,
                            height: `${2 + Math.random() * 3}px`,
                        }}
                    />
                ))}
            </div>

            <motion.div
                className="login-container"
                initial={{ y: 40, opacity: 0, scale: 0.9 }}
                animate={{ y: 0, opacity: 1, scale: 1 }}
                transition={{ delay: 0.2, duration: 0.8, type: 'spring', bounce: 0.3 }}
            >
                {/* Logo & Header */}
                <motion.div
                    className="login-header"
                    initial={{ y: -20, opacity: 0 }}
                    animate={{ y: 0, opacity: 1 }}
                    transition={{ delay: 0.4, duration: 0.6 }}
                >
                    <div className="logo-container">
                        <div className="logo-glow" />
                        <Shield className="logo-icon" size={40} />
                        <div className="logo-ring" />
                    </div>
                    <h1 className="login-title">Insider Fraud Detection</h1>
                    <p className="login-subtitle">Network Security Monitoring System</p>
                </motion.div>

                {/* Login Form */}
                <motion.form
                    className="login-form"
                    onSubmit={handleSubmit}
                    initial={{ y: 20, opacity: 0 }}
                    animate={{ y: 0, opacity: 1 }}
                    transition={{ delay: 0.6, duration: 0.6 }}
                >
                    {error && (
                        <motion.div
                            className="error-message"
                            initial={{ opacity: 0, x: -10 }}
                            animate={{ opacity: 1, x: 0 }}
                        >
                            <AlertCircle size={16} />
                            <span>{error}</span>
                        </motion.div>
                    )}

                    <div className="input-group">
                        <div className="input-icon">
                            <User size={18} />
                        </div>
                        <input
                            id="login-username"
                            type="text"
                            placeholder="Username"
                            value={username}
                            onChange={(e) => setUsername(e.target.value)}
                            autoComplete="username"
                        />
                        <div className="input-focus-line" />
                    </div>

                    <div className="input-group">
                        <div className="input-icon">
                            <Lock size={18} />
                        </div>
                        <input
                            id="login-password"
                            type={showPassword ? 'text' : 'password'}
                            placeholder="Password"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            autoComplete="current-password"
                        />
                        <button
                            type="button"
                            className="toggle-password"
                            onClick={() => setShowPassword(!showPassword)}
                            tabIndex={-1}
                        >
                            {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                        </button>
                        <div className="input-focus-line" />
                    </div>

                    <motion.button
                        id="login-submit"
                        type="submit"
                        className={`login-btn ${loading ? 'loading' : ''}`}
                        disabled={loading}
                        whileHover={{ scale: 1.02 }}
                        whileTap={{ scale: 0.98 }}
                    >
                        {loading ? (
                            <div className="btn-loader">
                                <div className="spinner" />
                                <span>Authenticating...</span>
                            </div>
                        ) : (
                            <>
                                <Shield size={18} />
                                <span>Access System</span>
                            </>
                        )}
                    </motion.button>
                </motion.form>

                {/* Footer */}
                <motion.div
                    className="login-footer"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: 0.8, duration: 0.6 }}
                >
                    <div className="status-dot" />
                    <span>Secure Connection Established</span>
                </motion.div>
            </motion.div>
        </motion.div>
    )
}
