import os
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database.database import Base, get_db
from app.models.models import CellTower

# Setup in-memory SQLite for testing database queries
SQLALCHEMY_DATABASE_URL = "sqlite://"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    # Seed a test tower in Banashankari coordinate region
    db = TestingSessionLocal()
    tower = CellTower(
        mcc=404, mnc=45, tac=100, cell_id=1001,
        latitude=12.9300, longitude=77.5410, range=1000.0, technology="LTE"
    )
    db.add(tower)
    db.commit()
    db.close()

def test_register_and_login():
    reg_response = client.post(
        "/api/auth/register",
        json={"email": "test@telelocate.in", "password": "password123"}
    )
    assert reg_response.status_code == 201
    assert reg_response.json()["email"] == "test@telelocate.in"

    login_response = client.post(
        "/api/auth/login",
        json={"email": "test@telelocate.in", "password": "password123"}
    )
    assert login_response.status_code == 200
    assert "access_token" in login_response.json()

def test_device_registration_security():
    client.post("/api/auth/register", json={"email": "test@telelocate.in", "password": "password123"})
    login_data = client.post("/api/auth/login", json={"email": "test@telelocate.in", "password": "password123"}).json()
    token = login_data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    dev_response = client.post(
        "/api/devices/register",
        json={"device_id": "test_device", "device_name": "Pixel 7"},
        headers=headers
    )
    assert dev_response.status_code == 201

    list_unauth = client.get("/api/devices")
    assert list_unauth.status_code == 401

    list_auth = client.get("/api/devices", headers=headers)
    assert list_auth.status_code == 200
    assert len(list_auth.json()) == 1
    assert list_auth.json()[0]["device_id"] == "test_device"

def test_cellular_location_fallback():
    payload = {
        "device_id": "simulated_phone",
        "device_name": "Samsung S23",
        "timestamp": 1786627056000,
        "network": {
            "type": "4G LTE",
            "battery": 85,
            "cell_id": 1001,
            "lac": 100,
            "mcc": 404,
            "mnc": 45,
            "rssi": -70
        }
    }
    update_resp = client.post("/api/location/update", json=payload)
    assert update_resp.status_code == 200
    
    trilateration_data = update_resp.json()["trilateration"]
    assert trilateration_data is not None
    assert trilateration_data["lat"] == 12.9300
    assert trilateration_data["lon"] == 77.5410

def test_websocket_realtime_broadcast():
    payload = {
        "device_id": "simulated_phone",
        "device_name": "Samsung S23",
        "timestamp": 1786627056000,
        "gps": {
            "lat": 12.9300,
            "lon": 77.5410,
            "accuracy": 10.0,
            "speed": 0.0
        }
    }
    
    with client.websocket_connect("/ws/devices/simulated_phone") as websocket:
        update_resp = client.post("/api/location/update", json=payload)
        assert update_resp.status_code == 200
        
        ws_data = websocket.receive_json()
        assert ws_data is not None
        assert ws_data["latitude"] == 12.9300
        assert ws_data["longitude"] == 77.5410
        assert ws_data["source"] == "GPS"

def test_bluetooth_offline_detection():
    # 1. Register lost device under user
    client.post("/api/auth/register", json={"email": "test@telelocate.in", "password": "password123"})
    login_data = client.post("/api/auth/login", json={"email": "test@telelocate.in", "password": "password123"}).json()
    token = login_data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    client.post("/api/devices/register", json={"device_id": "lost_phone", "device_name": "Lost Phone"}, headers=headers)

    # 2. Generate rotating BLE ID
    import time
    from app.algorithms.ble_privacy import generate_rotating_id
    now_ms = int(time.time() * 1000)
    rotating_id = generate_rotating_id("lost_phone", now_ms)

    # 3. Report crowdsourced detection from another device
    obs_payload = {
        "anonymous_detection_id": rotating_id,
        "observer_device_id": "observer_node",
        "observer_lat": 12.9250,
        "observer_lon": 77.5460,
        "rssi": -60,
        "timestamp": now_ms
    }
    report_resp = client.post("/api/bluetooth/report", json=obs_payload)
    assert report_resp.status_code == 201

    # 4. Fetch lost phone location to verify recovered BLE fix
    loc_resp = client.get("/api/devices/lost_phone/location", headers=headers)
    assert loc_resp.status_code == 200
    
    loc_data = loc_resp.json()
    assert loc_data["source"] == "BLUETOOTH_DETECTION"
    assert loc_data["latitude"] == 12.9250
    assert loc_data["longitude"] == 77.5460
