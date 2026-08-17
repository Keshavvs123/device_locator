from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    ForeignKey,
    BigInteger,
    DateTime,
    Boolean
)

from sqlalchemy.orm import relationship

from app.database.database import Base


# ============================================================
# USER
# ============================================================

class User(Base):

    __tablename__ = "users"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    email = Column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )

    password_hash = Column(
        String(255),
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    devices = relationship(
        "Device",
        back_populates="owner",
        cascade="all, delete-orphan"
    )


# ============================================================
# DEVICE
# ============================================================

class Device(Base):

    __tablename__ = "devices"

    device_id = Column(
        String(100),
        primary_key=True,
        index=True
    )

    owner_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    device_name = Column(
        String(100),
        nullable=False
    )

    phone_number = Column(
        String(30),
        unique=True,
        nullable=True
    )

    registered_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    # ========================================================
    # LOST DEVICE RECOVERY
    # ========================================================

    recovery_enabled = Column(
        Boolean,
        default=False,
        nullable=False
    )

    recovery_code_hash = Column(
        String(255),
        unique=True,
        nullable=True,
        index=True
    )

    # ========================================================
    # RELATIONSHIPS
    # ========================================================

    owner = relationship(
        "User",
        back_populates="devices"
    )

    locations = relationship(
        "Location",
        back_populates="device",
        cascade="all, delete-orphan"
    )

    cell_observations = relationship(
        "CellObservation",
        back_populates="device",
        cascade="all, delete-orphan"
    )


# ============================================================
# DEVICE PERMISSION
# ============================================================

class DevicePermission(Base):

    __tablename__ = "device_permissions"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    device_id = Column(
        String(100),
        ForeignKey("devices.device_id"),
        nullable=False
    )

    authorized_user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    status = Column(
        String(50),
        default="ACTIVE"
    )


# ============================================================
# LOCATION
# ============================================================

class Location(Base):

    __tablename__ = "locations"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    device_id = Column(
        String(100),
        ForeignKey("devices.device_id"),
        nullable=False
    )

    latitude = Column(
        Float,
        nullable=False
    )

    longitude = Column(
        Float,
        nullable=False
    )

    accuracy = Column(
        Float,
        nullable=False
    )

    source = Column(
        String(50),
        nullable=False
    )

    confidence = Column(
        Float,
        nullable=False
    )

    timestamp = Column(
        BigInteger,
        nullable=False
    )

    device = relationship(
        "Device",
        back_populates="locations"
    )


# ============================================================
# CELL OBSERVATION
# ============================================================

class CellObservation(Base):

    __tablename__ = "cell_observations"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    device_id = Column(
        String(100),
        ForeignKey("devices.device_id"),
        nullable=False
    )

    mcc = Column(
        Integer,
        nullable=False
    )

    mnc = Column(
        Integer,
        nullable=False
    )

    tac = Column(
        Integer,
        nullable=False
    )

    cell_id = Column(
        Integer,
        nullable=False
    )

    pci = Column(
        Integer,
        nullable=True
    )

    rsrp = Column(
        Integer,
        nullable=True
    )

    rsrq = Column(
        Integer,
        nullable=True
    )

    rssi = Column(
        Integer,
        nullable=True
    )

    network_type = Column(
        String(20),
        nullable=True
    )

    timestamp = Column(
        BigInteger,
        nullable=False
    )

    device = relationship(
        "Device",
        back_populates="cell_observations"
    )


# ============================================================
# CELL TOWER
# ============================================================

class CellTower(Base):

    __tablename__ = "cell_towers"

    tower_id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    mcc = Column(
        Integer,
        nullable=False
    )

    mnc = Column(
        Integer,
        nullable=False
    )

    tac = Column(
        Integer,
        nullable=False
    )

    cell_id = Column(
        Integer,
        nullable=False
    )

    latitude = Column(
        Float,
        nullable=False
    )

    longitude = Column(
        Float,
        nullable=False
    )

    range = Column(
        Float,
        nullable=False
    )

    technology = Column(
        String(50),
        nullable=False
    )


# ============================================================
# BLUETOOTH DETECTION
# ============================================================

class BluetoothDetection(Base):

    __tablename__ = "bluetooth_detections"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    anonymous_detection_id = Column(
        String(255),
        nullable=False
    )

    observer_device_id = Column(
        String(100),
        nullable=False
    )

    observer_lat = Column(
        Float,
        nullable=False
    )

    observer_lon = Column(
        Float,
        nullable=False
    )

    rssi = Column(
        Integer,
        nullable=False
    )

    timestamp = Column(
        BigInteger,
        nullable=False
    )