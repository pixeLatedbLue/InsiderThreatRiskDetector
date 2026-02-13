import { useState } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { AnimatePresence } from 'framer-motion'
import LoginPage from './pages/LoginPage.jsx'
import TransitionScreen from './pages/TransitionScreen.jsx'
import Dashboard from './pages/Dashboard.jsx'

function App() {
  const [user, setUser] = useState(null)
  const [showTransition, setShowTransition] = useState(false)
  const [transitionDone, setTransitionDone] = useState(false)

  const handleLogin = (userData) => {
    setUser(userData)
    setShowTransition(true)
  }

  const handleTransitionComplete = () => {
    setShowTransition(false)
    setTransitionDone(true)
  }

  const handleLogout = () => {
    setUser(null)
    setShowTransition(false)
    setTransitionDone(false)
  }

  return (
    <AnimatePresence mode="wait">
      {!user && !showTransition && !transitionDone && (
        <LoginPage key="login" onLogin={handleLogin} />
      )}
      {user && showTransition && !transitionDone && (
        <TransitionScreen
          key="transition"
          user={user}
          onComplete={handleTransitionComplete}
        />
      )}
      {user && transitionDone && (
        <Dashboard key="dashboard" user={user} onLogout={handleLogout} />
      )}
    </AnimatePresence>
  )
}

export default App
