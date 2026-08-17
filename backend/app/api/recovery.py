import hashlib
import secrets
import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.models import Device, Location


router = APIRouter(
    prefix="/api/recovery",
    tags=["Lost Device Recovery"]
)


# ============================================================
# REQUEST MODELS
# ============================================================

class EnableRecoveryRequest(BaseModel):
    device_id: str


class DisableRecoveryRequest(BaseModel):
    device_id: str


class LocateDeviceRequest(BaseModel):
    phone_number: str
    recovery_code: str


# ============================================================
# HASH RECOVERY CODE
# ============================================================

def hash_recovery_code(code: str) -> str:
    return hashlib.sha256(
        code.encode("utf-8")
    ).hexdigest()


# ============================================================
# NORMALIZE PHONE NUMBER
# ============================================================

def normalize_phone_number(phone_number: str) -> str:
    """
    Converts common Indian phone-number formats to:

        +91XXXXXXXXXX

    Examples:

        +919148436600
        +91 9148436600
        +91-9148436600
        919148436600
        9148436600

    all become:

        +919148436600
    """

    if not phone_number:
        return ""

    # Remove spaces, -, (, ), etc.
    digits = re.sub(
        r"\D",
        "",
        phone_number
    )

    # Already contains India country code
    if digits.startswith("91") and len(digits) == 12:
        return "+" + digits

    # Normal 10-digit Indian mobile number
    if len(digits) == 10:
        return "+91" + digits

    # Return cleaned value for other formats
    return "+" + digits if digits else ""


# ============================================================
# ENABLE RECOVERY
# ============================================================

@router.post("/enable")
def enable_recovery(
    payload: EnableRecoveryRequest,
    db: Session = Depends(get_db)
):

    device = (
        db.query(Device)
        .filter(
            Device.device_id ==
            payload.device_id
        )
        .first()
    )

    if not device:
        raise HTTPException(
            status_code=404,
            detail="Device not found"
        )

    # --------------------------------------------------------
    # Generate recovery code
    # --------------------------------------------------------

    raw_code = (
        secrets.token_hex(4).upper()
        + "-"
        + secrets.token_hex(4).upper()
    )

    device.recovery_enabled = True

    device.recovery_code_hash = (
        hash_recovery_code(raw_code)
    )

    db.commit()

    return {
        "status": "success",
        "device_id": device.device_id,
        "recovery_enabled": True,
        "recovery_code": raw_code,
        "message": (
            "Save this recovery code securely. "
            "It will be required to locate this device."
        )
    }


# ============================================================
# DISABLE RECOVERY
# ============================================================

@router.post("/disable")
def disable_recovery(
    payload: DisableRecoveryRequest,
    db: Session = Depends(get_db)
):

    device = (
        db.query(Device)
        .filter(
            Device.device_id ==
            payload.device_id
        )
        .first()
    )

    if not device:
        raise HTTPException(
            status_code=404,
            detail="Device not found"
        )

    device.recovery_enabled = False
    device.recovery_code_hash = None

    db.commit()

    return {
        "status": "success",
        "device_id": device.device_id,
        "recovery_enabled": False
    }


# ============================================================
# LOCATE LOST DEVICE
# ============================================================

@router.post("/locate")
def locate_device(
    payload: LocateDeviceRequest,
    db: Session = Depends(get_db)
):

    # ========================================================
    # NORMALIZE INPUTS
    # ========================================================

    phone_number = normalize_phone_number(
        payload.phone_number
    )

    recovery_code = (
        payload.recovery_code
        .strip()
        .upper()
    )

    if not phone_number:
        raise HTTPException(
            status_code=422,
            detail="Phone number is required"
        )

    if not recovery_code:
        raise HTTPException(
            status_code=422,
            detail="Recovery code is required"
        )

    # ========================================================
    # FIND DEVICE BY NORMALIZED PHONE NUMBER
    # ========================================================

    devices = (
        db.query(Device)
        .filter(
            Device.phone_number.isnot(None)
        )
        .all()
    )

    device = None

    for candidate in devices:

        candidate_phone = normalize_phone_number(
            candidate.phone_number
        )

        if candidate_phone == phone_number:

            device = candidate
            break

    if not device:

        raise HTTPException(
            status_code=404,
            detail=(
                "No registered device found "
                "for this phone number"
            )
        )

    # ========================================================
    # CHECK RECOVERY STATUS
    # ========================================================

    if not device.recovery_enabled:

        raise HTTPException(
            status_code=403,
            detail=(
                "Recovery is not enabled "
                "for this device"
            )
        )

    # ========================================================
    # VERIFY RECOVERY CODE
    # ========================================================

    code_hash = hash_recovery_code(
        recovery_code
    )

    if (
        not device.recovery_code_hash
        or device.recovery_code_hash != code_hash
    ):

        raise HTTPException(
            status_code=403,
            detail="Invalid recovery code"
        )

    # ========================================================
    # GET LATEST LOCATION
    # ========================================================

    latest_location = (
        db.query(Location)
        .filter(
            Location.device_id ==
            device.device_id
        )
        .order_by(
            Location.timestamp.desc()
        )
        .first()
    )

    # ========================================================
    # DEVICE FOUND BUT NO LOCATION
    # ========================================================

    if not latest_location:

        return {
            "status": "success",

            "device_id":
                device.device_id,

            "device_name":
                device.device_name,

            "phone_number":
                device.phone_number,

            "location_available":
                False,

            "message":
                "The device has not uploaded a location yet."
        }

    # ========================================================
    # RETURN LATEST LOCATION
    # ========================================================

    return {
        "status": "success",

        "device_id":
            device.device_id,

        "device_name":
            device.device_name,

        "phone_number":
            device.phone_number,

        "location_available":
            True,

        "latitude":
            latest_location.latitude,

        "longitude":
            latest_location.longitude,

        "accuracy":
            latest_location.accuracy,

        "source":
            latest_location.source,

        "confidence":
            latest_location.confidence,

        "timestamp":
            latest_location.timestamp
    }