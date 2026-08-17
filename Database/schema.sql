-- Database Schema for Real-Time Mobile Localization System
-- Supports SQLite and PostgreSQL (via compatible DDL)

-- Table for registered devices
CREATE TABLE IF NOT EXISTS devices (
    device_id VARCHAR(100) PRIMARY KEY,
    device_name VARCHAR(100) NOT NULL,
    phone_number VARCHAR(30) UNIQUE,
    registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table for cell towers (simulated mapping)
CREATE TABLE IF NOT EXISTS towers (
    cell_id INTEGER NOT NULL,
    lac INTEGER NOT NULL,
    mcc INTEGER NOT NULL,
    mnc INTEGER NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    carrier VARCHAR(100),
    PRIMARY KEY (cell_id, lac, mcc, mnc)
);

-- Table for incoming location telemetry
CREATE TABLE IF NOT EXISTS location_updates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id VARCHAR(100) NOT NULL,
    timestamp BIGINT NOT NULL,
    gps_lat DOUBLE PRECISION,
    gps_lon DOUBLE PRECISION,
    gps_accuracy DOUBLE PRECISION,
    gps_speed DOUBLE PRECISION,
    network_type VARCHAR(20),
    battery_level INTEGER,
    cell_id INTEGER,
    lac INTEGER,
    mcc INTEGER,
    mnc INTEGER,
    rssi INTEGER,
    est_lat DOUBLE PRECISION,
    est_lon DOUBLE PRECISION,
    est_accuracy DOUBLE PRECISION,
    is_online BOOLEAN DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (device_id) REFERENCES devices(device_id)
);

-- Indexing for quick querying
CREATE INDEX IF NOT EXISTS idx_location_updates_device ON location_updates(device_id);
CREATE INDEX IF NOT EXISTS idx_location_updates_timestamp ON location_updates(timestamp);

-- Table for neighboring cell details
CREATE TABLE IF NOT EXISTS neighboring_cells (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    update_id INTEGER NOT NULL,
    cell_id INTEGER NOT NULL,
    lac INTEGER NOT NULL,
    rssi INTEGER NOT NULL,
    FOREIGN KEY (update_id) REFERENCES location_updates(id) ON DELETE CASCADE
);
