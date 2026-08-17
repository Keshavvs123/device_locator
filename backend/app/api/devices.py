import time
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.models import Device, DevicePermission, Location
from app.schemas.schemas import DeviceRegister, DeviceOut
from app.security.security import get_current_user


router = APIRouter(
    prefix="/api/devices",
    tags=["Devices"]
)


# ============================================================
# REGISTER DEVICE
# ============================================================

@router.post(
    "/register",
    response_model=DeviceOut,
    status_code=status.HTTP_201_CREATED
)
def register_device(
    payload: DeviceRegister,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    db_device = db.query(Device).filter(
        Device.device_id == payload.device_id
    ).first()

    # --------------------------------------------------------
    # Handle duplicate phone numbers
    # --------------------------------------------------------

    if payload.phone_number:

        existing_phone = db.query(Device).filter(
            Device.phone_number == payload.phone_number
        ).all()

        for dev in existing_phone:

            if dev.device_id != payload.device_id:
                dev.phone_number = None

        db.commit()

    # --------------------------------------------------------
    # Existing device
    # --------------------------------------------------------

    if db_device:

        if db_device.owner_id != current_user.id:

            raise HTTPException(
                status_code=400,
                detail="Device ID is already registered by another user"
            )

        db_device.device_name = payload.device_name
        db_device.phone_number = payload.phone_number

        db.commit()
        db.refresh(db_device)

        return db_device

    # --------------------------------------------------------
    # New device
    # --------------------------------------------------------

    device = Device(
        device_id=payload.device_id,
        device_name=payload.device_name,
        phone_number=payload.phone_number,
        owner_id=current_user.id
    )

    db.add(device)
    db.commit()
    db.refresh(device)

    return device


# ============================================================
# LIST OWNED + AUTHORIZED DEVICES
# ============================================================

@router.get(
    "",
    response_model=List[DeviceOut]
)
def list_devices(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    # Devices owned by current user
    owned = db.query(Device).filter(
        Device.owner_id == current_user.id
    ).all()

    # Devices shared with current user
    authorized_permissions = db.query(
        DevicePermission
    ).filter(
        DevicePermission.authorized_user_id == current_user.id,
        DevicePermission.status == "ACTIVE"
    ).all()

    authorized_ids = [
        permission.device_id
        for permission in authorized_permissions
    ]

    authorized = []

    if authorized_ids:

        authorized = db.query(Device).filter(
            Device.device_id.in_(authorized_ids)
        ).all()

    # Remove duplicates while preserving order
    devices = []

    seen = set()

    for device in owned + authorized:

        if device.device_id not in seen:

            devices.append(device)
            seen.add(device.device_id)

    return devices


# ============================================================
# DEVICE STATUS
# ============================================================

@router.get(
    "/{device_id}/status"
)
def get_device_status(
    device_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    device = db.query(Device).filter(
        Device.device_id == device_id
    ).first()

    if not device:

        raise HTTPException(
            status_code=404,
            detail="Device not found"
        )

    # --------------------------------------------------------
    # Authorization
    # --------------------------------------------------------

    is_owner = (
        device.owner_id == current_user.id
    )

    is_authorized = db.query(
        DevicePermission
    ).filter_by(
        device_id=device_id,
        authorized_user_id=current_user.id,
        status="ACTIVE"
    ).first() is not None

    if not is_owner and not is_authorized:

        raise HTTPException(
            status_code=403,
            detail="Not authorized to track this device"
        )

    # --------------------------------------------------------
    # Latest location
    # --------------------------------------------------------

    latest_loc = db.query(Location).filter(
        Location.device_id == device_id
    ).order_by(
        Location.timestamp.desc()
    ).first()

    if not latest_loc:

        return {
            "device_id": device_id,
            "device_name": device.device_name,
            "status": "OFFLINE",
            "battery": None,
            "network_type": None,
            "last_updated": None,
            "latitude": None,
            "longitude": None,
            "accuracy": None,
            "source": "NO_LOCATION"
        }

    now_ms = int(
        time.time() * 1000
    )

    age_ms = now_ms - latest_loc.timestamp

    is_online = age_ms < 60000

    return {
        "device_id": device_id,
        "device_name": device.device_name,

        "status":
            "ONLINE"
            if is_online
            else "OFFLINE",

        "last_updated":
            latest_loc.timestamp,

        "age_ms":
            age_ms,

        "source":
            latest_loc.source,

        "accuracy":
            latest_loc.accuracy,

        "latitude":
            latest_loc.latitude,

        "longitude":
            latest_loc.longitude
    }