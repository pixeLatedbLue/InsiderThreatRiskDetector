import { useState } from 'react'
import { motion } from 'framer-motion'
import { Shield, Eye, EyeOff, Lock, User, AlertCircle } from 'lucide-react'
import api from '../api'
import './LoginPage.css'
import './FiberCable.css'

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
            {/* Data Cable Interior Background */}
            <div className="login-bg">
                {/* Circular Tunnel - Cable Interior */}
                <div className="tunnel-container">
                    {Array.from({ length: 15 }).map((_, i) => (
                        <div
                            key={i}
                            className="tunnel-ring"
                            style={{
                                animationDelay: `${-i * 0.4}s`,
                            }}
                        />
                    ))}
                </div>

                {/* Fiber Optic Strands - Vertical light lines */}
                <div className="fiber-strands">
                    {Array.from({ length: 30 }).map((_, i) => (
                        <div
                            key={i}
                            className="fiber-strand"
                            style={{
                                left: `${(i / 30) * 100}%`,
                                animationDelay: `${Math.random() * 3}s`,
                                height: `${60 + Math.random() * 40}%`,
                                opacity: 0.3 + Math.random() * 0.4,
                            }}
                        />
                    ))}
                </div>

                {/* Light Pulses traveling through cable */}
                <div className="light-pulses">
                    {Array.from({ length: 12 }).map((_, i) => (
                        <div
                            key={i}
                            className="light-pulse"
                            style={{
                                animationDelay: `${i * 0.8}s`,
                                top: `${20 + Math.random() * 60}%`,
                            }}
                        />
                    ))}
                </div>

                {/* Data Stream Lines flowing along cable */}
                <div className="data-streams">
                    {Array.from({ length: 15 }).map((_, i) => (
                        <div
                            key={i}
                            className="data-stream"
                            style={{
                                top: `${Math.random() * 100}%`,
                                animationDelay: `${Math.random() * 3}s`,
                                animationDuration: `${1.5 + Math.random() * 1.5}s`,
                            }}
                        />
                    ))}
                </div>

                {/* Circular fiber pattern for depth */}
                <div className="fiber-pattern" />

                {/* Radial gradient overlay */}
                <div className="radial-overlay" />
            </div>

            {/* Light particles streaming forward */}
            <div className="particles">
                {Array.from({ length: 60 }).map((_, i) => (
                    <div
                        key={i}
                        className="particle"
                        style={{
                            left: `${Math.random() * 100}%`,
                            top: `${Math.random() * 100}%`,
                            animationDelay: `${Math.random() * 5}s`,
                            animationDuration: `${3 + Math.random() * 3}s`,
                            width: `${1 + Math.random() * 2}px`,
                            height: `${15 + Math.random() * 30}px`,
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
