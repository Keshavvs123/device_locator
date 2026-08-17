import React from 'react'
import { Activity, Battery, Shield, Info, MapPin } from 'lucide-react'

function TelemetrySidebar({ device, latestLocation }) {
  const getSourceColor = (source) => {
    switch (source) {
      case 'GPS':
        return 'text-blue-400 bg-blue-500/10 border-blue-500/20'
      case 'NETWORK':
        return 'text-sky-400 bg-sky-500/10 border-sky-500/20'
      case 'CELL_TOWER':
        return 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20'
      default:
        return 'text-slate-400 bg-slate-500/10 border-slate-500/20'
    }
  }

  const formatTime = (ts) => {
    if (!ts) return 'N/A'
    return new Date(ts).toLocaleTimeString()
  }

  return (
    <div className="w-full md:w-80 bg-dark-800 border-t md:border-t-0 md:border-l border-slate-800/80 flex flex-col shrink-0 overflow-y-auto">
      
      {/* Telemetry Panel Header */}
      <div className="p-5 border-b border-slate-800/80">
        <h2 className="font-bold text-white tracking-wide text-sm uppercase">Active Telemetry</h2>
        <p className="text-[11px] text-slate-400 mt-0.5">Real-time coordinates and signal parameters</p>
      </div>

      <div className="p-5 space-y-6">
        
        {/* Connection Fix Badge */}
        <div>
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block mb-2">Positioning Fix</span>
          {latestLocation ? (
            <div className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border text-xs font-semibold ${getSourceColor(latestLocation.source)}`}>
              <Activity className="w-3.5 h-3.5" />
              <span>{latestLocation.source} FIX ACTIVE</span>
            </div>
          ) : (
            <span className="text-slate-500 text-xs italic">Awaiting device telemetry sync...</span>
          )}
        </div>

        {/* Coordinates Panel */}
        {latestLocation && (
          <div className="space-y-4">
            <div>
              <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block mb-2">Fixed Coordinates</span>
              <div className="bg-dark-700/40 border border-slate-800/80 rounded-xl p-4 space-y-2 font-mono">
                <div className="flex items-center justify-between text-xs">
                  <span className="text-slate-400">LATITUDE</span>
                  <span className="text-slate-200 font-bold">
                    {latestLocation.latitude !== null ? latestLocation.latitude.toFixed(6) : 'N/A'}
                  </span>
                </div>
                <div className="flex items-center justify-between text-xs">
                  <span className="text-slate-400">LONGITUDE</span>
                  <span className="text-slate-200 font-bold">
                    {latestLocation.longitude !== null ? latestLocation.longitude.toFixed(6) : 'N/A'}
                  </span>
                </div>
              </div>
            </div>

            {/* Accuracy uncertainty bounds */}
            <div>
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Estimated Uncertainty</span>
                <span className="text-xs font-bold text-slate-200">
                  {latestLocation.accuracy !== null ? `${latestLocation.accuracy.toFixed(0)}m` : 'N/A'}
                </span>
              </div>
              <div className="w-full bg-slate-800/80 h-2 rounded-full overflow-hidden">
                <div 
                  className={`h-full rounded-full transition-all duration-500 ${
                    latestLocation.accuracy !== null && latestLocation.accuracy <= 25 
                      ? 'bg-blue-500' 
                      : latestLocation.accuracy !== null && latestLocation.accuracy <= 100 
                      ? 'bg-sky-500' 
                      : 'bg-emerald-500'
                  }`}
                  style={{ width: `${latestLocation.accuracy !== null ? Math.min(100, (latestLocation.accuracy / 1500) * 100) : 0}%` }}
                />
              </div>
            </div>

            {/* Quality metadata summary cards */}
            <div className="grid grid-cols-2 gap-3">
              <div className="bg-dark-700/20 border border-slate-800/80 rounded-xl p-3">
                <span className="text-[9px] font-bold text-slate-400 uppercase tracking-wider block">Fix Time</span>
                <span className="text-xs font-semibold text-slate-200 mt-1 block">
                  {formatTime(latestLocation.timestamp)}
                </span>
              </div>
              
              <div className="bg-dark-700/20 border border-slate-800/80 rounded-xl p-3">
                <span className="text-[9px] font-bold text-slate-400 uppercase tracking-wider block">Confidence</span>
                <span className="text-xs font-semibold text-slate-200 mt-1 block">
                  {latestLocation.confidence !== null ? `${(latestLocation.confidence * 100).toFixed(0)}%` : 'N/A'}
                </span>
              </div>
            </div>
          </div>
        )}

        {/* Battery & Health status panel */}
        <div className="border-t border-slate-800/80 pt-5 space-y-4">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Status Summary</span>
          <div className="space-y-3">
            <div className="flex items-center justify-between text-xs text-slate-300">
              <div className="flex items-center gap-2">
                <Battery className="w-4 h-4 text-slate-400" />
                <span>Battery Level</span>
              </div>
              <span className="font-semibold text-slate-100">85%</span>
            </div>

            <div className="flex items-center justify-between text-xs text-slate-300">
              <div className="flex items-center gap-2">
                <Shield className="w-4 h-4 text-slate-400" />
                <span>Permissions Guard</span>
              </div>
              <span className="font-semibold text-emerald-400">AUTHORIZED</span>
            </div>

            <div className="flex items-center justify-between text-xs text-slate-300">
              <div className="flex items-center gap-2">
                <MapPin className="w-4 h-4 text-slate-400" />
                <span>Sync Profile</span>
              </div>
              <span className="font-semibold text-slate-200">Continuous</span>
            </div>
          </div>
        </div>

        {/* Academic Watermark note */}
        <div className="p-4 bg-blue-500/5 border border-blue-500/10 rounded-xl flex gap-3 text-xs text-slate-400 leading-relaxed">
          <Info className="w-4 h-4 text-blue-400 shrink-0 mt-0.5" />
          <span>This locator service is configured for authorized devices in the Banashankari coordinate region.</span>
        </div>

      </div>
    </div>
  )
}

export default TelemetrySidebar
