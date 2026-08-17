# Real-Time Mobile Localization System Using GPS and Cellular Network Information

A production-quality real-time mobile tracking and cellular localization system. This system tracks only the user's Android device (with permission) by acquiring GPS coordinates and cellular network details (Cell ID, LAC/TAC, MCC, MNC, RSSI). The backend maps these details to simulated cell tower locations in a database and estimates coordinates using a Levenberg-Marquardt trilateration solver (NumPy/SciPy), displaying updates on an interactive Leaflet dark-themed dashboard.

---

## Key Features

1. **Android Client Application (Java)**:
   - Real-time GPS and cellular signal scanning.
   - Foreground Service for background telemetry tracking.
   - Room Database local caching for offline storage.
   - WorkManager scheduling for automated syncing when network recovers.
   - User-configurable backend endpoints and tracked Device IDs.

2. **Backend Server (Python Flask)**:
   - REST API interface to receive client location packages.
   - SciPy and NumPy mathematical trilateration engine.
   - SQLAlchemy ORM compatible with SQLite/PostgreSQL database engines.
   - Interactive Dark-Theme Web Dashboard serving Leaflet maps, Chart.js metrics, and CSV reporting.

3. **Integrated Web Route Simulator**:
   - A browser-based mock route simulator centered in San Francisco.
   - Simulates signal loss, shadowing path loss, and streams location packages to test the entire system in real-time without requiring a physical device.

---

## Project Directory Structure

```
device_locator/
├── AndroidApp/          # Android Studio Project Source Code (Java)
│   ├── app/             # Application Module (Retrofit, Room, FusedLocation)
│   └── build.gradle     # Gradle Build scripts
├── Backend/             # Python Flask REST API server
│   ├── app.py           # REST APIs, dashboard routes, server bootstrapper
│   ├── config.py        # Environmental configurations
│   ├── database.py      # SQLAlchemy schemas, SQLite seeding
│   ├── requirements.txt # Python dependency file
│   └── trilateration.py # NumPy/SciPy trilateration math model
├── Dashboard/           # Front-end static assets & templates
│   ├── static/css       # Premium Dark Theme stylesheet
│   ├── static/js        # Leaflet, ChartJS and mock route Javascript code
│   └── templates        # Dashboard dashboard HTML template
├── Database/            # Server SQL resources
│   ├── schema.sql       # Database table definitions
│   └── seed_data.sql    # Seed file containing simulated SF towers
├── API/                 # API documentation
│   └── openapi.yaml     # OpenAPI 3.0 specs for API endpoints
├── Documentation/       # Technical specs and manual documents
│   ├── SRS.md           # Software Requirements Specification
│   ├── SystemDesign.md  # Sequence, Class, and ER diagrams
│   ├── UserManual.md    # Installation and compilation guides
│   └── TestingReport.md # QA test plan and unit validations
├── Testing/             # Testing tools
│   ├── test_backend.py  # Python unittest suite
│   └── generate_mock_data.py # CLI mock telemetry streaming script
└── README.md            # Project overview and quickstart instructions
```

---

## Quickstart Guide

### 1. Start Flask Backend
From the root project directory:
```bash
cd Backend
pip install -r requirements.txt
python app.py
```
*The server will start on `http://localhost:5000` and automatically initialize and seed the SQLite database.*

### 2. Run Backend Unit Tests
From the root directory:
```bash
python -m unittest Testing/test_backend.py
```

### 3. Open Web Dashboard & Run Simulation
1. Open your browser and navigate to `http://localhost:5000/`.
2. To demonstrate real-time localization immediately, click the yellow **"Run Mock Route Simulation"** button in the lower-left overlay on the map.
3. You will observe blue markers (GPS), green markers (Cellular Trilateration Estimates), dashed tower connections, speed telemetry, and live signal charts populating in real-time.

---

## Technical Specifications

### Mathematical Model (Cellular Trilateration)
Estimates receiver coordinates $(x, y)$ by minimizing the error residuals relative to $N \ge 3$ tower coordinates $(x_i, y_i)$:

$$d_i = 10^{\frac{A - RSSI_i}{10 \cdot \eta}}$$

$$\min_{x, y} \sum_{i=1}^N \left( \sqrt{(x - x_i)^2 + (y - y_i)^2} - d_i \right)^2$$

Linearizes the equations using Least Squares to identify an initial guess $(x_0, y_0)$, and refines using SciPy's `scipy.optimize.least_squares` optimization.
