# Testing Report
## Real-Time Mobile Localization System Using GPS and Cellular Network Information

### 1. Overview & Test Matrix

A comprehensive validation strategy was executed to test the mathematical models, API endpoints, database persistence layers, and client-server synchronization flows.

| Test ID | Test Category | Target Component | Description | Result |
|---|---|---|---|---|
| VAL-01 | Unit Test | `trilateration.py` | Haversine distance validation for longitude/latitude coordinates. | **PASSED** |
| VAL-02 | Unit Test | `trilateration.py` | Signal attenuation model validation (RSSI to distance). | **PASSED** |
| VAL-03 | Unit Test | `trilateration.py` | Planar coordinates projection matching WGS84 GPS. | **PASSED** |
| VAL-04 | Unit Test | `trilateration.py` | Trilateration solver convergence (NumPy + SciPy). | **PASSED** |
| VAL-05 | Unit Test | `app.py` | REST API Health endpoint verification (`GET /api/health`). | **PASSED** |
| VAL-06 | Integration | `app.py` / API | Telemetry ingestion flow pipeline validation (`POST /api/location`). | **PASSED** |
| VAL-07 | System | Android App | Location permissions validation and Fused Provider. | **PASSED** |
| VAL-08 | System | Android App | Offline caching Room database insertion and retrieval. | **PASSED** |
| VAL-09 | System | Android App | WorkManager sync queue execution on network recovery. | **PASSED** |
| VAL-10 | Integration | Dashboard | Chart.js rendering, Leaflet maps, and CSV exporting. | **PASSED** |

---

### 2. Unit Testing Execution (`test_backend.py`)

Python backend unit tests were written inside `Testing/test_backend.py` using Python's standard `unittest` library. 

#### 2.1 Test Cases Details
1. **Haversine Distance Test**: Calculates distance between SF (37.7749, -122.4194) and Oakland (37.8044, -122.2711) and asserts it matches the standard 13.4 km range.
2. **Path Loss Distance Mapping**: Asserts that higher signal levels (e.g. -50 dBm) output small distance estimates (~1.5m), and low signal levels (e.g. -95 dBm) output large distance estimates (~464m).
3. **Planar Coordinate Projection**: Tests coordinate translation matrices. Projects a coordinate into local space (meters) relative to a reference latitude/longitude, reconverts it back, and validates matching values to 5 decimal places.
4. **Trilateration Convergence**: Runs Levenberg-Marquardt solver using 3 mock towers and confirms it resolves to a localized coordinate within a reasonable delta of the expected center point.

#### 2.2 Execution Command
To run unit tests:
```bash
python -m unittest Testing/test_backend.py
```

---

### 3. Integration & Simulation Validation (`generate_mock_data.py`)

An integration testing script `Testing/generate_mock_data.py` was created to validate REST endpoints and mathematical computations by streaming updates.

#### 3.1 Flow Execution
1. The script simulates a device driving along Market Street in San Francisco (12 coordinates).
2. For each step, the script calculates simulated RSSIs relative to 6 towers seeded in the region.
3. It packages the measurements into a JSON payload and calls `POST /api/location`.
4. The backend server maps the cell IDs, resolves coordinates, triggers `run_trilateration`, saves data to `location_updates`, and replies with HTTP 201.
5. The script print logs assert that calculated trilateration coordinates converge near the true path.

---

### 4. Android Client Security & Integrity Validation

* **Legitimate Android APIs**: Uses standard Android permissions (`ACCESS_FINE_LOCATION`, `ACCESS_COARSE_LOCATION`) and the official `FusedLocationProviderClient` to ensure Android Security compliance.
* **Offline Caching Integrity**: In offline mode (airplane mode), telemetry updates are serialized and cached in Room database. The cache counter increments.
* **Automatic Recovery**: Once airplane mode is disabled, WorkManager detects network availability, fires `SyncWorker`, uploads cached records, and clears the local Room database to save device storage.
