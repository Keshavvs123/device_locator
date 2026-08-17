from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field


# ============================================================
# USER
# ============================================================

class UserCreate(BaseModel):

    email: EmailStr

    password: str = Field(
        ...,
        min_length=6
    )


class UserOut(BaseModel):

    id: int

    email: str

    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):

    access_token: str

    token_type: str


# ============================================================
# DEVICE
# ============================================================

class DeviceRegister(BaseModel):

    device_id: str = Field(
        ...,
        min_length=3
    )

    device_name: str = Field(
        ...,
        min_length=1
    )

    phone_number: Optional[str] = None


class DeviceOut(BaseModel):

    device_id: str

    device_name: str

    phone_number: Optional[str]

    registered_at: datetime

    class Config:
        from_attributes = True


# ============================================================
# GPS
# ============================================================

class GPSData(BaseModel):

    lat: float

    lon: float

    accuracy: float

    speed: float


# ============================================================
# SERVING NETWORK CELL
# ============================================================

class NetworkData(BaseModel):

    type: str

    battery: int

    cell_id: int

    lac: int

    mcc: int

    mnc: int

    rssi: int

    # LTE / 5G measurements

    pci: int = 0

    rsrp: int = 0

    rsrq: int = 0


# ============================================================
# NEIGHBOR CELL
# ============================================================

class NeighborData(BaseModel):

    cell_id: int

    lac: int

    rssi: int

    pci: int = 0

    rsrp: int = 0

    rsrq: int = 0


# ============================================================
# LOCATION UPDATE
# ============================================================

class LocationUpdatePayload(BaseModel):

    device_id: str

    device_name: str

    phone_number: Optional[str] = None

    timestamp: int

    gps: Optional[GPSData] = None

    network: Optional[NetworkData] = None

    neighbors: Optional[List[NeighborData]] = None


# ============================================================
# LOCATION RESPONSE
# ============================================================

class LocationOut(BaseModel):

    latitude: Optional[float] = None

    longitude: Optional[float] = None

    accuracy: Optional[float] = None

    source: str

    confidence: Optional[float] = None

    timestamp: int

    class Config:
        from_attributes = True