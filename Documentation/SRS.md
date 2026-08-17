# Software Requirements Specification (SRS)
## Real-Time Mobile Localization System Using GPS and Cellular Network Information

### 1. Introduction

#### 1.1 Purpose
This document specifies the software requirements for the "Real-Time Mobile Localization System Using GPS and Cellular Network Information." The primary goal of the system is to demonstrate mobile device localization by integrating standard GPS tracking with server-side cellular network trilateration.

#### 1.2 Scope
The application tracks only the user's Android device (with permission) and provides visual estimates of the device's location. The system gathers GPS coordinates and cell tower metrics (Cell ID, LAC, MCC, MNC, RSSI/RSRP) and transmits them to a centralized Python Flask server. The server calculates estimated coordinates using a mathematical trilateration model. 

#### 1.3 Intended Audience
This SRS is written for final-year project assessors, software developers, system architects, and testers evaluating this system for academic or deployment validation.

---

### 2. General Description

#### 2.1 Product Perspective
The system consists of three main components:
1. **Android Client Application**: A mobile application that runs in the foreground or background (using a Foreground Service) to capture GPS and cellular cell telemetry, caching data locally in SQLite when offline and uploading it to the backend via a REST API.
2. **Backend Server (Flask API)**: An API server that ingests device logs, computes cell-based location estimates using a SciPy non-linear least squares optimization algorithm, and exposes endpoints for data retrieval and metrics.
3. **Web Dashboard**: A responsive browser interface utilizing Leaflet maps, Chart.js graphs, and telemetry cards to monitor device history, speeds, battery percentages, and signal quality metrics in real-time.

```
+-------------+      REST API (JSON)      +----------------+
| Android App | <=======================> | Flask Backend  |
|  (Room DB)  |                           | (NumPy/SciPy)  |
+-------------+                           +-------+--------+
                                                  |
                                                  v
                                          +-------+--------+
                                          | Web Dashboard  |
                                          | (Leaflet Map)  |
                                          +----------------+
```

#### 2.2 System Features
* **GPS Telemetry Acquisition**: Real-time acquisition of latitude, longitude, velocity, and accuracy.
* **Cell Info Scan**: Scan and retrieve primary serving and neighboring cell details.
* **Offline Caching**: Fail-safe SQLite storage using Android Room with automatic sync capabilities (WorkManager) when connectivity is restored.
* **Trilateration Localization Simulator**: Calculation of device position using nearby cell tower locations and signal strength attenuation distance equations.
* **Interactive Map Tracking**: OpenStreetMap integration showing true GPS trails and confidence estimate boundaries.
* **CSV Export**: Export location logs to a CSV sheet.

---

### 3. Functional Requirements

#### 3.1 Mobile Client
* **FR-MC-1 (GPS Acquisition)**: The mobile application must acquire GPS coordinates at configurable intervals (default: 5 seconds).
* **FR-MC-2 (Cellular Scan)**: The application must scan for registered and neighboring cells via `TelephonyManager` APIs.
* **FR-MC-3 (Permissions)**: The application must request runtime permissions for `ACCESS_FINE_LOCATION`, `ACCESS_COARSE_LOCATION`, `ACCESS_BACKGROUND_LOCATION` (Android 10+), and `READ_PHONE_STATE`.
* **FR-MC-4 (Offline Storage)**: If internet connectivity is unavailable, the application must store updates locally inside Room database.
* **FR-MC-5 (Synchronization)**: The application must use WorkManager to sync cached updates once network connection returns.
* **FR-MC-6 (Background Execution)**: The application must maintain tracking inside a Foreground Service with a sticky notification.

#### 3.2 Backend Server
* **FR-BS-1 (Location Ingestion)**: The server must expose a `POST /api/location` endpoint to ingest updates.
* **FR-BS-2 (Trilateration Engine)**: The server must run a mathematical trilateration solver using NumPy and SciPy when cellular network info is uploaded.
* **FR-BS-3 (Database CRUD)**: The server must store and query updates, device registrations, and cell tower databases.
* **FR-BS-4 (Data Endpoints)**: The server must provide `/api/latest`, `/api/history`, and `/api/statistics` endpoints for telemetry mapping.

#### 3.3 Dashboard Interface
* **FR-DB-1 (Live Tracking)**: The dashboard must display current GPS location and estimated cellular positions on a dark-themed Leaflet map.
* **FR-DB-2 (Interactive Overlays)**: Toggles must allow the user to enable/disable GPS layers, cellular boundaries, and tower markers.
* **FR-DB-3 (Trend Analytics)**: The dashboard must render real-time graphs showing battery percentages, signal strengths, and accuracy margins.
* **FR-DB-4 (Route Simulation)**: A mock simulation runner must feed route coordinates to test dashboard tracking instantly.

---

### 4. Non-Functional Requirements

#### 4.1 Security
* **Authentication**: The system must track only devices matching registered `device_id` values.
* **Legitimate APIs**: The app must use official Android APIs and only track the device it is running on, complying with Google Play policies.

#### 4.2 Reliability
* **Data Integrity**: Location data must not be lost when connectivity transitions between online and offline. Room cache serves as a persistent queue.

#### 4.3 Performance
* **Latency**: Map updates must reflect client uploads within 1 second of API ingestion.
* **Trilateration Runtime**: Optimization solver convergence must complete in under 50ms per update to prevent request backlog.

#### 4.4 Portability & Accessibility
* **Cross-Browser Support**: Web Dashboard must render cleanly on Chrome, Firefox, Safari, and Edge.
* **Device Compatibility**: Android App must run on API Level 26 (Android 8.0 Oreo) and above.
