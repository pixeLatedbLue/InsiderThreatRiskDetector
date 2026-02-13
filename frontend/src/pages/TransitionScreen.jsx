import { useEffect, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Shield, Wifi, Server, Cpu, Lock, CheckCircle, Scan, Database, Radio } from 'lucide-react'
import './TransitionScreen.css'

const BOOT_STEPS = [
    { icon: Lock, label: 'Authenticating credentials...', color: '#7c3aed' },
    { icon: Shield, label: 'Verifying security clearance...', color: '#a78bfa' },
    { icon: Database, label: 'Loading threat database...', color: '#3b82f6' },
    { icon: Wifi, label: 'Connecting to network interfaces...', color: '#06b6d4' },
    { icon: Scan, label: 'Initializing network scanner...', color: '#10b981' },
    { icon: Server, label: 'Starting monitoring agents...', color: '#f59e0b' },
    { icon: Radio, label: 'Enabling real-time telemetry...', color: '#ef4444' },
    { icon: Cpu, label: 'System ready.', color: '#10b981' },
]

export default function TransitionScreen({ user, onComplete }) {
    const [currentStep, setCurrentStep] = useState(0)
    const [completed, setCompleted] = useState(false)

    useEffect(() => {
        const interval = setInterval(() => {
            setCurrentStep((prev) => {
                if (prev >= BOOT_STEPS.length - 1) {
                    clearInterval(interval)
                    setCompleted(true)
                    setTimeout(onComplete, 1200)
                    return prev
                }
                return prev + 1
            })
        }, 500)
        return () => clearInterval(interval)
    }, [onComplete])

    const progress = ((currentStep + 1) / BOOT_STEPS.length) * 100

    return (
        <motion.div
            className="transition-page"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0, scale: 1.1, filter: 'blur(10px)' }}
            transition={{ duration: 0.6 }}
        >
            {/* Background effects */}
            <div className="trans-bg">
                <div className="hex-grid" />
                <div className="trans-orb trans-orb-1" />
                <div className="trans-orb trans-orb-2" />
            </div>

            {/* Central animation */}
            <div className="transition-content">
                {/* Shield animation */}
                <motion.div
                    className="shield-wrapper"
                    animate={completed ? { scale: [1, 1.2, 0] } : { scale: 1 }}
                    transition={{ duration: 0.8, ease: 'easeInOut' }}
                >
                    <div className="shield-outer-ring">
                        <svg viewBox="0 0 100 100" className="ring-svg">
                            <circle
                                cx="50" cy="50" r="46"
                                fill="none"
                                stroke="rgba(124, 58, 237, 0.15)"
                                strokeWidth="2"
                            />
                            <motion.circle
                                cx="50" cy="50" r="46"
                                fill="none"
                                stroke="url(#ringGrad)"
                                strokeWidth="2.5"
                                strokeLinecap="round"
                                strokeDasharray={`${progress * 2.89} ${289 - progress * 2.89}`}
                                transform="rotate(-90 50 50)"
                                animate={{ strokeDasharray: `${progress * 2.89} ${289 - progress * 2.89}` }}
                                transition={{ duration: 0.4 }}
                            />
                            <defs>
                                <linearGradient id="ringGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                                    <stop offset="0%" stopColor="#7c3aed" />
                                    <stop offset="100%" stopColor="#06b6d4" />
                                </linearGradient>
                            </defs>
                        </svg>
                    </div>

                    <motion.div
                        className="shield-icon-wrap"
                        animate={{
                            rotate: [0, 5, -5, 0],
                        }}
                        transition={{ duration: 2, repeat: Infinity, ease: 'easeInOut' }}
                    >
                        {completed ? (
                            <CheckCircle size={48} className="shield-check" />
                        ) : (
                            <Shield size={48} className="shield-main" />
                        )}
                    </motion.div>
                </motion.div>

                {/* Welcome text */}
                <motion.div
                    className="welcome-text"
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.3 }}
                >
                    <h2>Welcome, <span className="gradient-text">{user.username}</span></h2>
                    <p className="role-badge">{user.role.toUpperCase()}</p>
                </motion.div>

                {/* Boot sequence */}
                <div className="boot-sequence">
                    {BOOT_STEPS.map((step, i) => {
                        const Icon = step.icon
                        const isActive = i === currentStep
                        const isDone = i < currentStep

                        return (
                            <motion.div
                                key={i}
                                className={`boot-step ${isDone ? 'done' : ''} ${isActive ? 'active' : ''}`}
                                initial={{ opacity: 0, x: -20 }}
                                animate={{
                                    opacity: i <= currentStep ? 1 : 0.3,
                                    x: i <= currentStep ? 0 : -20,
                                }}
                                transition={{ delay: i * 0.05, duration: 0.3 }}
                            >
                                <div
                                    className="step-icon"
                                    style={{ color: isDone ? '#10b981' : isActive ? step.color : '#64748b' }}
                                >
                                    {isDone ? <CheckCircle size={14} /> : <Icon size={14} />}
                                </div>
                                <span className="step-label" style={{
                                    color: isDone ? '#10b981' : isActive ? step.color : '#64748b'
                                }}>
                                    {step.label}
                                </span>
                                {isActive && (
                                    <motion.div
                                        className="step-cursor"
                                        animate={{ opacity: [1, 0] }}
                                        transition={{ duration: 0.5, repeat: Infinity }}
                                    />
                                )}
                            </motion.div>
                        )
                    })}
                </div>

                {/* Progress bar */}
                <div className="progress-container">
                    <div className="progress-track">
                        <motion.div
                            className="progress-fill"
                            animate={{ width: `${progress}%` }}
                            transition={{ duration: 0.4 }}
                        />
                    </div>
                    <span className="progress-label">{Math.round(progress)}%</span>
                </div>
            </div>
        </motion.div>
    )
}
