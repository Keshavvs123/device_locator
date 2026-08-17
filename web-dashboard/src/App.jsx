import React, { useState } from 'react'
import Login from './components/Login'
import MapDashboard from './components/MapDashboard'

function App() {
  const [token, setToken] = useState(localStorage.getItem('token') || '')

  const handleLogout = () => {
    localStorage.removeItem('token')
    setToken('')
  }

  return (
    <div class="h-screen w-screen bg-dark-900 text-slate-100 flex overflow-hidden">
      {token ? (
        <MapDashboard token={token} onLogout={handleLogout} />
      ) : (
        <Login onLoginSuccess={(newToken) => {
          localStorage.setItem('token', newToken)
          setToken(newToken)
        }} />
      )}
    </div>
  )
}

export default App
