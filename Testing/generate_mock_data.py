import json
import urllib.request
import time
import math
import random

# Base configurations
SERVER_URL = "http://localhost:5000/api/location"
DEVICE_ID = "android_test_01"

# Simulated cell towers coordinates (matching database seeds)
TOWERS = [
    {"cell_id": 1001, "lac": 100, "mcc": 404, "mnc": 45, "latitude": 12.9780, "longitude": 77.5910, "name": "Airtel MG Road"},
    {"cell_id": 1002, "lac": 100, "mcc": 405, "mnc": 840, "latitude": 12.9690, "longitude": 77.5990, "name": "Jio Cubbon Park"},
    {"cell_id": 1003, "lac": 100, "mcc": 404, "mnc": 45, "latitude": 12.9620, "longitude": 77.5850, "name": "Airtel Richmond Town"},
    {"cell_id": 1004, "lac": 100, "mcc": 405, "mnc": 840, "latitude": 12.9820, "longitude": 77.6050, "name": "Jio Ulsoor"},
    {"cell_id": 1005, "lac": 100, "mcc": 404, "mnc": 45, "latitude": 12.9730, "longitude": 77.5750, "name": "Airtel Majestic"},
    {"cell_id": 1006, "lac": 100, "mcc": 405, "mnc": 840, "latitude": 12.9890, "longitude": 77.5850, "name": "Jio Vasanth Nagar"}
]

# Simulated GPS route points
ROUTE = [
    {"lat": 12.9716, "lon": 77.5946, "speed": 0.0, "battery": 90},
    {"lat": 12.9725, "lon": 77.5960, "speed": 2.5, "battery": 90},
    {"lat": 12.9736, "lon": 77.5975, "speed": 4.1, "battery": 89},
    {"lat": 12.9749, "lon": 77.5990, "speed": 3.8, "battery": 89},
    {"lat": 12.9762, "lon": 77.6005, "speed": 4.5, "battery": 88},
    {"lat": 12.9775, "lon": 77.6020, "speed": 3.2, "battery": 88},
    {"lat": 12.9790, "lon": 77.6035, "speed": 1.2, "battery": 87},
    {"lat": 12.9805, "lon": 77.6045, "speed": 2.8, "battery": 87},
    {"lat": 12.9820, "lon": 77.6030, "speed": 3.6, "battery": 86},
    {"lat": 12.9835, "lon": 77.6015, "speed": 4.0, "battery": 86},
    {"lat": 12.9825, "lon": 77.5990, "speed": 3.1, "battery": 85},
    {"lat": 12.9810, "lon": 77.5965, "speed": 2.2, "battery": 85}
]

def haversine_meters(lat1, lon1, lat2, lon2):
    R = 6371000.0 # Earth radius in meters
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = math.sin(d_lat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def simulate_signals(lat, lon):
    """Calculates simulated RSSI values based on distance to seeded cell towers."""
    signals = []
    for t in TOWERS:
        dist = haversine_meters(lat, lon, t["latitude"], t["longitude"])
        # Log-distance path loss: RSSI = A - 10 * eta * log10(dist)
        # eta = 3.0, A = -45 dBm
        if dist < 1.0:
            rssi = -45
        else:
            rssi = -45 - 10 * 3.0 * math.log10(dist)
        
        # Add random shadowing variance
        rssi += random.uniform(-4, 4)
        rssi = int(round(rssi))
        # Clamp to realistic cellular signals
        rssi = max(-113, min(-50, rssi))
        
        signals.append({
            "cell_id": t["cell_id"],
            "lac": t["lac"],
            "mcc": t["mcc"],
            "mnc": t["mnc"],
            "rssi": rssi,
            "dist": dist
        })
    
    # Sort by RSSI descending (strongest/closest first)
    signals.sort(key=lambda x: x["rssi"], reverse=True)
    return signals

def main():
    print(f"Starting mock data generation streaming to {SERVER_URL}...")
    
    for i, pt in enumerate(ROUTE):
        # 1. Simulate signals for current coordinate
        signals = simulate_signals(pt["lat"], pt["lon"])
        
        # Serving cell is the strongest signal
        serving = signals[0]
        # Neighbors are the next 3 cells within range
        neighbors = [{"cell_id": s["cell_id"], "lac": s["lac"], "rssi": s["rssi"]} for s in signals[1:4]]
        
        payload = {
            "device_id": DEVICE_ID,
            "device_name": "Python Route Generator",
            "timestamp": int(time.time() * 1000) - (len(ROUTE) - i) * 10000, # staggering historical timestamps
            "gps": {
                "lat": pt["lat"],
                "lon": pt["lon"],
                "accuracy": round(random.uniform(3.5, 6.0), 1),
                "speed": pt["speed"]
            },
            "network": {
                "type": "4G LTE",
                "battery": pt["battery"],
                "cell_id": serving["cell_id"],
                "lac": serving["lac"],
                "mcc": serving["mcc"],
                "mnc": serving["mnc"],
                "rssi": serving["rssi"]
            },
            "neighbors": neighbors,
            "is_online": True
        }

        # Issue POST request
        req = urllib.request.Request(SERVER_URL)
        req.add_header('Content-Type', 'application/json; charset=utf-8')
        jsondata = json.dumps(payload).encode('utf-8')
        req.add_header('Content-Length', len(jsondata))
        
        try:
            with urllib.request.urlopen(req, jsondata, timeout=3) as response:
                resp_body = response.read().decode('utf-8')
                resp_json = json.loads(resp_body)
                print(f"Point {i+1}/{len(ROUTE)} synced: Status {response.status}, Est Lat/Lon: {resp_json['trilateration']['lat']}, {resp_json['trilateration']['lon']} (Acc: {resp_json['trilateration']['accuracy']:.1f}m)")
        except Exception as e:
            print(f"Error posting point {i+1}: {e}. Make sure the Flask server is running on port 5000.")
        
        # Sleep briefly between updates
        time.sleep(0.5)

    print("Mock data streaming completed.")

if __name__ == '__main__':
    main()
