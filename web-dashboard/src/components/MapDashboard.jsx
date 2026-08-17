import React, { useState, useEffect } from 'react'
import { Radio, ShieldAlert, LogOut, Cpu, Compass, HardDrive, RefreshCw } from 'lucide-react'
import DeviceMap from './DeviceMap'
import TelemetrySidebar from './TelemetrySidebar'

function MapDashboard({ token, onLogout }) {
  const [devices, setDevices] = useState([])
  const [selectedDevice, setSelectedDevice] = useState(null)
  const [latestLocation, setLatestLocation] = useState(null)
  const [history, setHistory] = useState([])
  const [cellTowers, setCellTowers] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const API_BASE = 'http://localhost:5000'

  // 1. Fetch devices list on load
  const fetchDevices = async () => {
    try {
      const response = await fetch(`${API_BASE}/api/devices`, {
        headers: { 'Authorization': `Bearer ${token}` }
      })
      if (!response.ok) throw new Error('Failed to load devices')
      const data = await response.json()
      setDevices(data)
      if (data.length > 0 && !selectedDevice) {
        setSelectedDevice(data[0])
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchDevices()
  }, [token])

  // 2. Fetch selected device location telemetry
  const fetchTelemetry = async (deviceId) => {
    if (!deviceId) return
    try {
      // Get latest location
      const locResponse = await fetch(`${API_BASE}/api/devices/${deviceId}/location`, {
        headers: { 'Authorization': `Bearer ${token}` }
      })
      if (locResponse.ok) {
        const locData = await locResponse.json()
        setLatestLocation(locData)
      } else {
        setLatestLocation(null)
      }

      // Get historical tracing routes
      const histResponse = await fetch(`${API_BASE}/api/devices/${deviceId}/history?limit=30`, {
        headers: { 'Authorization': `Bearer ${token}` }
      })
      if (histResponse.ok) {
        const histData = await histResponse.json()
        setHistory(histData)
      }
    } catch (err) {
      console.error('Telemetry fetch failed:', err)
    }
  }

  // Poll for location updates every 5 seconds as fallback/live update mechanism
  useEffect(() => {
    if (!selectedDevice) return
    fetchTelemetry(selectedDevice.device_id)
    
    const interval = setInterval(() => {
      fetchTelemetry(selectedDevice.device_id)
    }, 5000)

    return () => clearInterval(interval)
  }, [selectedDevice, token])

  // Setup client websocket connection to backend
  useEffect(() => {
    if (!selectedDevice) return
    const wsUrl = `ws://localhost:5000/ws/devices/${selectedDevice.device_id}`
    const ws = new WebSocket(wsUrl)

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        if (data.latitude && data.longitude) {
          setLatestLocation(data)
          // Prepend to history trace
          setHistory(prev => [data, ...prev.slice(0, 29)])
        }
      } catch (err) {
        console.error("WS message parse failed:", err)
      }
    }

    return () => ws.close()
  }, [selectedDevice])

  return (
    <div className="flex-1 flex flex-col md:flex-row h-full overflow-hidden bg-dark-900">
      
      {/* 1. Sidebar Panel */}
      <div className="w-full md:w-80 bg-dark-800 border-r border-slate-800/80 flex flex-col shrink-0">
        
        {/* Sidebar Header */}
        <div className="p-5 border-b border-slate-800/80 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-500/10 rounded-lg border border-blue-500/20">
              <Compass className="w-5 h-5 text-blue-400" />
            </div>
            <div>
              <h1 className="font-bold text-white tracking-wide">Tracker Core</h1>
              <div className="flex items-center gap-1.5 mt-0.5">
                <span className="w-1.5 h-1.5 bg-emerald-500 rounded-full animate-ping" />
                <span className="text-[10px] text-slate-400 uppercase font-semibold">Active Node</span>
              </div>
            </div>
          </div>
          <button 
            onClick={onLogout}
            title="Log Out"
            className="p-2 text-slate-400 hover:text-red-400 hover:bg-red-500/10 rounded-lg transition-colors border border-transparent hover:border-red-500/20"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>

        {/* Devices list */}
        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          <div className="flex items-center justify-between text-xs font-semibold text-slate-400 uppercase tracking-wider px-2 mb-2">
            <span>Devices Network</span>
            <button onClick={fetchDevices} className="hover:text-white transition-colors">
              <RefreshCw className="w-3.5 h-3.5" />
            </button>
          </div>

          {loading ? (
            <div className="text-center text-slate-500 py-8 text-sm">Querying active nodes...</div>
          ) : error ? (
            <div className="p-3 bg-red-500/10 border border-red-500/20 rounded-xl text-red-400 text-xs flex items-start gap-2">
              <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          ) : devices.length === 0 ? (
            <div className="text-center text-slate-500 py-8 text-sm">No authorized nodes registered.</div>
          ) : (
            devices.map(device => {
              const isSelected = selectedDevice?.device_id === device.device_id
              return (
                <button
                  key={device.device_id}
                  onClick={() => setSelectedDevice(device)}
                  className={`w-full p-4 rounded-xl border text-left transition-all ${
                    isSelected 
                      ? 'bg-blue-500/10 border-blue-500/30 text-white shadow-lg shadow-blue-500/5' 
                      : 'bg-dark-700/30 border-slate-800 hover:border-slate-700 text-slate-300'
                  }`}
                >
                  <div className="flex items-start gap-3">
                    <Cpu className={`w-5 h-5 mt-0.5 ${isSelected ? 'text-blue-400' : 'text-slate-400'}`} />
                    <div className="truncate">
                      <p className="font-semibold text-sm truncate">{device.device_name}</p>
                      <p className="text-xs text-slate-400 truncate mt-0.5">ID: {device.device_id}</p>
                      {device.phone_number && (
                        <p className="text-[11px] text-slate-500 truncate mt-1">Num: {device.phone_number}</p>
                      )}
                    </div>
                  </div>
                </button>
              )
            })
          )}
        </div>
      </div>

      {/* 2. Interactive Map overlay */}
      <div className="flex-1 relative flex flex-col">
        <DeviceMap 
          latestLocation={latestLocation} 
          history={history}
        />
      </div>

      {/* 3. Right Status Panels */}
      {selectedDevice && (
        <TelemetrySidebar 
          device={selectedDevice} 
          latestLocation={latestLocation}
        />
      )}
    </div>
  )
}

export default MapDashboard
