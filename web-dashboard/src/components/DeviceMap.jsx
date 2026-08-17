import React, { useEffect } from 'react'
import { MapContainer, TileLayer, Marker, Popup, Circle, Polyline, useMap } from 'react-leaflet'
import L from 'leaflet'

// Helper component to programmatically center/pan map viewport
function ChangeView({ center }) {
  const map = useMap()
  useEffect(() => {
    if (center) {
      map.setView(center, map.getZoom())
    }
  }, [center])
  return null
}

function DeviceMap({ latestLocation, history }) {
  const defaultCenter = [12.9250, 77.5460] // Banashankari, Bangalore
  const hasValidCoords = latestLocation && latestLocation.latitude !== null && latestLocation.longitude !== null
  const center = hasValidCoords ? [latestLocation.latitude, latestLocation.longitude] : defaultCenter

  // Leaflet custom pulsing HTML divIcon configurations
  const gpsIcon = L.divIcon({
    className: 'gps-pulse-marker',
    iconSize: [20, 20],
    iconAnchor: [10, 10]
  })

  const cellIcon = L.divIcon({
    className: 'cell-pulse-marker',
    iconSize: [20, 20],
    iconAnchor: [10, 10]
  })

  // Format polyline coordinate trace arrays, filtering out unresolved location entries
  const traceCoordinates = history
    ? [...history].reverse().filter(h => h.latitude !== null && h.longitude !== null).map(h => [h.latitude, h.longitude])
    : []

  const isGPS = latestLocation?.source === 'GPS' || latestLocation?.source === 'NETWORK'
  const activeIcon = isGPS ? gpsIcon : cellIcon
  const circleColor = isGPS ? '#3b82f6' : '#10b981'

  return (
    <div className="flex-1 w-full h-full relative">
      <MapContainer 
        center={center} 
        zoom={14} 
        scrollWheelZoom={true} 
        className="w-full h-full"
      >
        <ChangeView center={hasValidCoords ? center : null} />
        
        {/* Dark Mode CartoDB Tile Layer */}
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
        />

        {/* Historical line trace overlay */}
        {traceCoordinates.length > 1 && (
          <Polyline 
            positions={traceCoordinates} 
            color="#3b82f6" 
            weight={3} 
            opacity={0.4} 
            dashArray="6, 8" 
          />
        )}

        {/* Current Active Location Marker */}
        {hasValidCoords && (
          <>
            <Marker position={center} icon={activeIcon}>
              <Popup>
                <div className="p-1 space-y-1 text-xs">
                  <p className="font-bold text-white uppercase text-[10px] tracking-wide text-blue-400">
                    Location Fix
                  </p>
                  <p><strong>Source:</strong> {latestLocation.source}</p>
                  <p><strong>Accuracy:</strong> {latestLocation.accuracy.toFixed(1)} m</p>
                  <p><strong>Confidence:</strong> {(latestLocation.confidence * 100).toFixed(0)}%</p>
                  <p className="text-[10px] text-slate-400 mt-1">
                    Timestamp: {new Date(latestLocation.timestamp).toLocaleTimeString()}
                  </p>
                </div>
              </Popup>
            </Marker>
            
            {/* Accuracy overlap bounds */}
            <Circle 
              center={center} 
              radius={latestLocation.accuracy} 
              pathOptions={{
                color: circleColor,
                fillColor: circleColor,
                fillOpacity: 0.1,
                weight: 1
              }}
            />
          </>
        )}
      </MapContainer>

      {/* Dynamic Watermark HUD */}
      <div className="absolute bottom-5 left-5 z-[1000] glass-panel px-4 py-2.5 rounded-xl pointer-events-none shadow-lg">
        <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Map Interface</p>
        <p className="text-xs font-semibold text-slate-200 mt-0.5">
          {latestLocation 
            ? latestLocation.source === 'CELL_NOT_FOUND' 
              ? 'Cell Tower Geolocation Unavailable' 
              : `${latestLocation.source} Mode - Active` 
            : 'Awaiting Coordinates...'}
        </p>
      </div>
    </div>
  )
}

export default DeviceMap
