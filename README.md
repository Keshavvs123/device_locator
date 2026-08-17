# Hybrid GPS + Cellular + Bluetooth Device Locator Hub

A production-quality real-time mobile tracking and cellular/Bluetooth localization system. The system tracks the user's Android device (with permission) by acquiring GPS coordinates, cell tower telemetry (MCC, MNC, LAC/TAC, CID), and BLE offline advertising keys, displaying updates in real-time on a Vite + React dashboard.

---

## Key Features

1. **Android Client Application (Kotlin)**:
   - Real-time GPS and cellular signal scanning.
   - Foreground Service for background telemetry tracking.
   - Room Database local caching for offline storage.
   - WorkManager scheduling for automated syncing when network recovers.
   - Built-in map overlays and configuration settings.

2. **Backend Server (FastAPI)**:
   - REST API interface to receive client location packages.
   - SciPy and NumPy mathematical trilateration engine.
   - PostgreSQL integration (with local SQLite fallback).
   - Real-time WebSocket event broadcaster.
   - **OpenCelliD API integration** for dynamic, real-time cell geolocation queries.
   - **Bluetooth Offline Tracking**: Privacy-preserving rotating daily BLE IDs and crowdsourced scans recovery.

3. **Vite React Web Dashboard**:
   - Modern, responsive dark-mode Leaflet map.
   - WebSocket listener for instant marker updates and trails.
   - Active telemetry sidebars showing signal quality and battery.

---

## Project Directory Structure

```
device_locator/
├── AndroidApp/          # Android Studio Kotlin Project
├── backend/             # FastAPI REST & WebSockets Backend Server
├── web-dashboard/       # Vite React Web Dashboard Source Code
├── API/                 # OpenAPI specification documentation
├── Documentation/       # Technical design specs and user manuals
├── Database/            # SQL schema & seeding resources
├── Testing/             # Automated test scripts
└── README.md            # Main project document
```

---

## 👥 Keshav & Nandani Collaboration Guidelines

To work in parallel without merge conflicts, tasks are split 50/50:

### 🎨 Nandani's Contribution Area (Frontend & Client UI)
Nandani focuses on the **React Web Dashboard** and **Android Client UI**, enhancing the visualization, map markers, and settings screens.

*   `web-dashboard/src/components/DeviceMap.jsx`: Enhance map layers, Leaflet trails, and coordinates centering.
*   `web-dashboard/src/components/TelemetrySidebar.jsx`: Add battery level trend charts or signal RSSI gauges.
*   `AndroidApp/app/src/main/res/layout/activity_main.xml`: Customize buttons, UI controls, and text sizes.

### ⚙️ Keshav's Contribution Area (Backend, Database & Security)
Keshav focuses on the **FastAPI Backend**, security validations, database query tuning, and mathematical optimization.

*   `backend/app/api/location.py`: Optimize PostgreSQL index queries and secure WebSocket connection states.
*   `backend/app/algorithms/estimation.py`: Refine path loss formulas ($\eta$) and weighted centroid math.
*   `backend/app/database/database.py`: Configure PostgreSQL connection pools and migrate tables.

---

## Quickstart Guide

### 1. Start FastAPI Backend
From the root project directory:
```bash
cd backend
$env:DATABASE_URL="sqlite:///./device_locator.db"
$env:OPENCELLID_API_KEY="your_api_key"
..\.venv\Scripts\uvicorn app.main:app --reload --host 0.0.0.0 --port 5000
```

### 2. Run Backend Unit Tests
From the root directory:
```bash
.venv\Scripts\python -m pytest backend/tests/test_auth.py
```

### 3. Start React Web Dashboard
From the root directory:
```bash
cd web-dashboard
npm run dev
```
Open [http://localhost:3000](http://localhost:3000) in your web browser.
