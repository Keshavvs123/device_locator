from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from app.database.database import engine, Base, SessionLocal
from app.models.models import CellTower
from app.api import auth, devices, location, cell, bluetooth, recovery
from app.api.connection_manager import manager

app = FastAPI(title="Hybrid Device Locator Backend", version="1.0.0")

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Bind Routers
app.include_router(auth.router)
app.include_router(devices.router)
app.include_router(location.router)
app.include_router(cell.router)
app.include_router(bluetooth.router)
app.include_router(recovery.router)

@app.websocket("/ws/devices/{device_id}")
async def websocket_endpoint(websocket: WebSocket, device_id: str):
    await manager.connect(device_id, websocket)
    try:
        while True:
            # Keep socket connection alive by waiting for client message
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(device_id, websocket)

# Seed initial cell towers data
@app.on_event("startup")
def startup_event():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Seed towers if empty
        if db.query(CellTower).count() == 0:
            towers = [
                CellTower(mcc=404, mnc=45, tac=100, cell_id=1001, latitude=12.9300, longitude=77.5410, range=1000.0, technology="LTE"),
                CellTower(mcc=405, mnc=840, tac=100, cell_id=1002, latitude=12.9210, longitude=77.5510, range=1200.0, technology="LTE"),
                CellTower(mcc=404, mnc=45, tac=100, cell_id=1003, latitude=12.9150, longitude=77.5380, range=1100.0, technology="LTE"),
                CellTower(mcc=405, mnc=840, tac=100, cell_id=1004, latitude=12.9350, longitude=77.5550, range=950.0, technology="LTE"),
                CellTower(mcc=404, mnc=45, tac=100, cell_id=1005, latitude=12.9260, longitude=77.5280, range=1150.0, technology="LTE"),
                CellTower(mcc=405, mnc=840, tac=100, cell_id=1006, latitude=12.9420, longitude=77.5420, range=1050.0, technology="LTE")
            ]
            for t in towers:
                db.add(t)
            db.commit()
            print("Successfully seeded cell towers database.")
    finally:
        db.close()
