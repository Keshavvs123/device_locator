import hashlib
from typing import Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.models.models import Device

def get_date_salt(timestamp_ms: int) -> str:
    dt = datetime.fromtimestamp(timestamp_ms / 1000.0, tz=timezone.utc)
    return dt.strftime("%Y-%m-%d")

def generate_rotating_id(device_id: str, timestamp_ms: int) -> str:
    date_salt = get_date_salt(timestamp_ms)
    raw_data = f"{device_id}:{date_salt}"
    return hashlib.sha256(raw_data.encode("utf-8")).hexdigest()

def match_device_for_id(db: Session, anonymous_id: str, timestamp_ms: int) -> Optional[str]:
    devices = db.query(Device).all()
    
    # Check today, yesterday (-24 hours), and tomorrow (+24 hours) to cover edge timezone transitions
    offsets = [-86400000, 0, 86400000]
    
    for dev in devices:
        for offset in offsets:
            candidate_id = generate_rotating_id(dev.device_id, timestamp_ms + offset)
            if candidate_id == anonymous_id:
                return dev.device_id
    return None
