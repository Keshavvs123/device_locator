# System Design Document
## Hybrid GPS + Cellular + Bluetooth Device Locator Hub

### 1. System Architecture

The ecosystem implements a decoupled client-server model consisting of:
* **Android Client App (Kotlin)**: Telemetry gatherer scanning fine GPS coordinates and carrier towers (MCC/MNC/LAC/CID).
* **FastAPI Backend (Python)**: Handles authorization verification, computes triangulation estimates, and coordinates data streaming.
* **React Web Dashboard (Vite/Tailwind)**: Renders the tracking UI using dark-mode Leaflet overlays.

```mermaid
graph TD
    AndroidClient[Android Kotlin Client] -->|HTTP POST Telemetry| FastAPI[FastAPI Backend]
    WebDashboard[React Web Dashboard] -->|WebSocket Connections| FastAPI
    FastAPI <--> DB[(PostgreSQL Database)]
```

---

### 2. Database Entity Relationship (ER) Diagram

The PostgreSQL relational model maintains user sessions, registrations, coordinates logs, cell observation metrics, and BLE scans:

```mermaid
erDiagram
    users ||--o{ devices : "owns"
    users ||--o{ device_permissions : "granted"
    devices ||--o{ locations : "logs"
    devices ||--o{ cell_observations : "reports"
    bluetooth_detections ||--o{ devices : "crowdsources"

    users {
        int id PK
        string email
        string password_hash
        timestamp created_at
    }

    devices {
        string device_id PK
        int owner_id FK
        string device_name
        string phone_number
        timestamp registered_at
    }

    device_permissions {
        int id PK
        string device_id FK
        int authorized_user_id FK
        string status
    }

    locations {
        int id PK
        string device_id FK
        double latitude
        double longitude
        double accuracy
        string source
        double confidence
        bigint timestamp
    }

    cell_observations {
        int id PK
        string device_id FK
        int mcc
        int mnc
        int tac
        int cell_id
        int rssi
        string network_type
        bigint timestamp
    }

    cell_towers {
        int tower_id PK
        int mcc
        int mnc
        int tac
        int cell_id
        double latitude
        double longitude
        double range
        string technology
    }

    bluetooth_detections {
        int id PK
        string anonymous_detection_id
        string observer_device_id
        double observer_lat
        double observer_lon
        int rssi
        bigint timestamp
    }
```

---

### 3. Sequence Diagram (Real-Time Location & Bluetooth Recovery)

```mermaid
sequenceDiagram
    autonumber
    actor TargetPhone as Lost Offline Phone
    actor Observer as Active Finder Phone
    participant Server as FastAPI Server
    participant DB as DB Engine
    participant Dash as React Dashboard

    Note over TargetPhone: Network goes Offline
    TargetPhone->>TargetPhone: Generate Daily Rolling BLE ID
    TargetPhone->>Observer: Broadcast BLE Advertisement ID
    Note over Observer: Detects lost phone's BLE ID
    Observer->>Server: POST /api/bluetooth/report (BLE ID, observer GPS, RSSI)
    Server->>DB: Save Bluetooth Detection Record
    
    Dash->>Server: Establish WebSocket (/ws/devices/lost_phone)
    Server->>DB: Check lost phone's latest coordinates
    Note over Server: Direct coordinates are missing/stale!
    Server->>DB: Query BLE observations matching lost phone hashes
    DB-->>Server: Return observer coordinate and signal RSSI
    Server->>Server: Compute distance offset from RSSI path loss
    Server->>Dash: Stream location payload (observer GPS, accuracy) via WebSocket
    Dash->>Dash: Plot location on Leaflet (Source: BLUETOOTH_DETECTION)
```

---

### 4. Localization Math Optimization

#### 4.1 Path Loss Distance Models
RSSI measurements are converted to distance meters using the log-distance path loss model:
$$d_i = 10^{\frac{A - RSSI_i}{10 \cdot \eta}}$$
where:
* $A$ is the reference RSSI at 1 meter (configured as $-45.0$ dBm).
* $\eta$ is the path loss exponent (configured as $3.0$ for urban areas).

#### 4.2 Non-Linear Optimization Trilateration
If 3 or more cell towers are observed:
We define the nonlinear objective function as the sum of squared distance errors:
$$\min_{x, y} \sum_{i=1}^{N} \left( \sqrt{(x - x_i)^2 + (y - y_i)^2} - d_i \right)^2$$
We solve this optimization program using SciPy's L-BFGS-B optimization algorithm, yielding coordinates $(x_{opt}, y_{opt})$ and estimating accuracy uncertainty circle radius based on residual distributions.
