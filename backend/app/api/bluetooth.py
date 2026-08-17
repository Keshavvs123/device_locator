from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.database.database import get_db
from app.models.models import BluetoothDetection

router = APIRouter(prefix="/api/bluetooth", tags=["Bluetooth Crowdsourcing"])

class BluetoothReportPayload(BaseModel):
    anonymous_detection_id: str
    observer_device_id: str
    observer_lat: float
    observer_lon: float
    rssi: int
    timestamp: int

@router.post("/report", status_code=status.HTTP_201_CREATED)
def report_bluetooth_detection(payload: BluetoothReportPayload, db: Session = Depends(get_db)):
    detection = BluetoothDetection(
        anonymous_detection_id=payload.anonymous_detection_id,
        observer_device_id=payload.observer_device_id,
        observer_lat=payload.observer_lat,
        observer_lon=payload.observer_lon,
        rssi=payload.rssi,
        timestamp=payload.timestamp
    )
    db.add(detection)
    db.commit()
    db.refresh(detection)
    return {"status": "success", "detection_id": detection.id}
