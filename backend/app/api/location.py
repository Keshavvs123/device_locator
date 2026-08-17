from typing import List

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    BackgroundTasks
)

from sqlalchemy.orm import Session

from app.database.database import get_db

from app.models.models import (
    Device,
    DevicePermission,
    Location,
    CellObservation,
    User
)

from app.schemas.schemas import (
    LocationUpdatePayload,
    LocationOut
)

from app.security.security import get_current_user

from app.algorithms.estimation import (
    estimate_cellular_location
)

from app.api.connection_manager import manager


router = APIRouter(
    tags=["Location"]
)


# ============================================================
# DEVICE AUTHORIZATION
# ============================================================

def verify_device_authorization(
    device_id: str,
    user_id: int,
    db: Session
):

    device = db.query(Device).filter(
        Device.device_id == device_id
    ).first()

    if not device:

        raise HTTPException(
            status_code=404,
            detail="Device not found"
        )

    is_owner = (
        device.owner_id == user_id
    )

    is_authorized = db.query(
        DevicePermission
    ).filter_by(
        device_id=device_id,
        authorized_user_id=user_id,
        status="ACTIVE"
    ).first() is not None

    if not is_owner and not is_authorized:

        raise HTTPException(
            status_code=403,
            detail="Not authorized to track this device"
        )

    return device


# ============================================================
# RECEIVE DEVICE LOCATION
# ============================================================

@router.post("/api/location")
@router.post("/api/location/update")
def update_device_location(

    payload: LocationUpdatePayload,

    background_tasks: BackgroundTasks,

    db: Session = Depends(get_db)
):

    # ========================================================
    # 1. FIND / REGISTER DEVICE
    # ========================================================

    device = db.query(Device).filter(
        Device.device_id == payload.device_id
    ).first()

    if not device:

        default_user = db.query(User).first()

        if not default_user:

            default_user = User(
                email="system@telelocate.in",
                password_hash="dummy_system_password"
            )

            db.add(default_user)

            db.commit()

            db.refresh(default_user)

        device = Device(
            device_id=payload.device_id,
            device_name=payload.device_name,
            phone_number=payload.phone_number,
            owner_id=default_user.id
        )

        db.add(device)

        db.commit()

        db.refresh(device)


    # ========================================================
    # 2. UPDATE PHONE NUMBER
    # ========================================================

    if payload.phone_number:

        other_devices = db.query(Device).filter(
            Device.phone_number ==
            payload.phone_number,

            Device.device_id !=
            payload.device_id

        ).all()

        for other in other_devices:

            other.phone_number = None

        db.commit()

        device.phone_number = (
            payload.phone_number
        )

        db.commit()


    # ========================================================
    # 3. DEFAULT LOCATION VALUES
    # ========================================================

    lat = None
    lon = None
    accuracy = None

    source = "UNKNOWN"

    confidence = None

    est_lat = None
    est_lon = None
    est_acc = None

    cellular_method = None


    # ========================================================
    # 4. BUILD NEIGHBOR LIST
    # ========================================================

    neighbors_list = []

    if payload.neighbors:

        for neighbor in payload.neighbors:

            if neighbor.cell_id == 0:
                continue

            neighbors_list.append({

                "cell_id":
                    neighbor.cell_id,

                "lac":
                    neighbor.lac,

                "rssi":
                    neighbor.rssi,

                "pci":
                    neighbor.pci,

                "rsrp":
                    neighbor.rsrp,

                "rsrq":
                    neighbor.rsrq
            })


    # ========================================================
    # 5. CELLULAR ESTIMATION
    # ========================================================

    if (
        payload.network
        and payload.network.cell_id != 0
    ):

        try:

            (
                est_lat,
                est_lon,
                est_acc,
                cellular_method

            ) = estimate_cellular_location(

                db=db,

                mcc=
                    payload.network.mcc,

                mnc=
                    payload.network.mnc,

                tac=
                    payload.network.lac,

                cell_id=
                    payload.network.cell_id,

                serving_rssi=
                    payload.network.rssi,

                serving_rsrp=
                    payload.network.rsrp,

                neighbors=
                    neighbors_list
            )

        except Exception as e:

            print(
                "Cellular estimation error:",
                e
            )

            est_lat = None
            est_lon = None
            est_acc = None

            cellular_method = (
                "CELL_ESTIMATION_ERROR"
            )


    # ========================================================
    # 6. GPS HAS PRIORITY
    # ========================================================

    if payload.gps:

        lat = payload.gps.lat

        lon = payload.gps.lon

        accuracy = payload.gps.accuracy


        if accuracy <= 25.0:

            source = "GPS"

            confidence = 0.99

        else:

            source = "NETWORK"

            confidence = 0.85


    # ========================================================
    # 7. CELLULAR FALLBACK
    # ========================================================

    elif (
        est_lat is not None
        and est_lon is not None
    ):

        lat = est_lat

        lon = est_lon

        accuracy = est_acc

        source = "CELL_TOWER"

        confidence = 0.50


    # ========================================================
    # 8. LAST KNOWN LOCATION
    # ========================================================

    else:

        last_loc = db.query(Location).filter(
            Location.device_id ==
            payload.device_id
        ).order_by(
            Location.timestamp.desc()
        ).first()

        if last_loc:

            lat = last_loc.latitude

            lon = last_loc.longitude

            accuracy = last_loc.accuracy

            source = "LAST_KNOWN"

            confidence = 0.30

        else:

            source = "CELL_NOT_FOUND"

            confidence = None


    # ========================================================
    # 9. SAVE LOCATION
    # ========================================================

    loc_id = None

    if (
        lat is not None
        and lon is not None
    ):

        loc = Location(

            device_id=
                payload.device_id,

            latitude=
                lat,

            longitude=
                lon,

            accuracy=
                accuracy,

            source=
                source,

            confidence=
                confidence,

            timestamp=
                payload.timestamp
        )

        db.add(loc)

        db.commit()

        db.refresh(loc)

        loc_id = loc.id


    # ========================================================
    # 10. SAVE SERVING CELL
    # ========================================================

    if payload.network:

        cell_obs = CellObservation(

            device_id=
                payload.device_id,

            mcc=
                payload.network.mcc,

            mnc=
                payload.network.mnc,

            tac=
                payload.network.lac,

            cell_id=
                payload.network.cell_id,

            pci=
                payload.network.pci,

            rsrp=
                payload.network.rsrp,

            rsrq=
                payload.network.rsrq,

            rssi=
                payload.network.rssi,

            network_type=
                payload.network.type,

            timestamp=
                payload.timestamp
        )

        db.add(cell_obs)


    # ========================================================
    # 11. SAVE NEIGHBOR CELLS
    # ========================================================

    for neighbor in neighbors_list:

        neighbor_obs = CellObservation(

            device_id=
                payload.device_id,

            mcc=
                payload.network.mcc
                if payload.network
                else 0,

            mnc=
                payload.network.mnc
                if payload.network
                else 0,

            tac=
                neighbor["lac"],

            cell_id=
                neighbor["cell_id"],

            pci=
                neighbor.get(
                    "pci",
                    0
                ),

            rsrp=
                neighbor.get(
                    "rsrp",
                    0
                ),

            rsrq=
                neighbor.get(
                    "rsrq",
                    0
                ),

            rssi=
                neighbor.get(
                    "rssi",
                    -100
                ),

            network_type=
                payload.network.type
                if payload.network
                else None,

            timestamp=
                payload.timestamp
        )

        db.add(neighbor_obs)


    # Commit serving + neighbors together

    if payload.network or neighbors_list:

        db.commit()


    # ========================================================
    # 12. REAL-TIME WEBSOCKET
    # ========================================================

    background_tasks.add_task(

        manager.broadcast,

        payload.device_id,

        {

            "device_id":
                payload.device_id,

            "latitude":
                lat,

            "longitude":
                lon,

            "accuracy":
                accuracy,

            "source":
                source,

            "confidence":
                confidence,

            "timestamp":
                payload.timestamp,

            "cellular_estimate":
                {

                    "latitude":
                        est_lat,

                    "longitude":
                        est_lon,

                    "accuracy":
                        est_acc,

                    "method":
                        cellular_method

                } if est_lat is not None
                else None
        }
    )


    # ========================================================
    # 13. RESPONSE
    # ========================================================

    return {

        "status":
            "success",

        "update_id":
            loc_id,

        "device_id":
            payload.device_id,

        "location":
            {

                "latitude":
                    lat,

                "longitude":
                    lon,

                "accuracy":
                    accuracy,

                "source":
                    source,

                "confidence":
                    confidence
            },

        "cellular_estimate":
            {

                "latitude":
                    est_lat,

                "longitude":
                    est_lon,

                "accuracy":
                    est_acc,

                "method":
                    cellular_method

            }
            if est_lat is not None
            else None
    }


# ============================================================
# GET LATEST LOCATION
# ============================================================

@router.get(
    "/api/devices/{device_id}/location",
    response_model=LocationOut
)
def get_latest_device_location(

    device_id: str,

    db: Session = Depends(get_db),

    current_user=Depends(
        get_current_user
    )
):

    verify_device_authorization(
        device_id,
        current_user.id,
        db
    )


    loc = db.query(Location).filter(
        Location.device_id ==
        device_id
    ).order_by(
        Location.timestamp.desc()
    ).first()


    if not loc:

        latest_obs = db.query(
            CellObservation
        ).filter(
            CellObservation.device_id ==
            device_id
        ).order_by(
            CellObservation.timestamp.desc()
        ).first()


        if latest_obs:

            return {

                "latitude":
                    None,

                "longitude":
                    None,

                "accuracy":
                    None,

                "source":
                    "CELL_NOT_FOUND",

                "confidence":
                    None,

                "timestamp":
                    latest_obs.timestamp
            }


        raise HTTPException(
            status_code=404,
            detail=
                "No location available for this device"
        )


    return loc


# ============================================================
# LOCATION HISTORY
# ============================================================

@router.get(
    "/api/devices/{device_id}/history",
    response_model=List[LocationOut]
)
def get_device_location_history(

    device_id: str,

    limit: int = 100,

    db: Session = Depends(get_db),

    current_user=Depends(
        get_current_user
    )
):

    verify_device_authorization(
        device_id,
        current_user.id,
        db
    )


    limit = max(
        1,
        min(limit, 1000)
    )


    history = db.query(Location).filter(
        Location.device_id ==
        device_id
    ).order_by(
        Location.timestamp.desc()
    ).limit(
        limit
    ).all()


    return history