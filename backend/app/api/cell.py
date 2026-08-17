import os
import json
import urllib.parse
import urllib.request
import urllib.error
from typing import List, Optional

from fastapi import APIRouter, Depends, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database.database import get_db
from app.models.models import CellTower


router = APIRouter(
    prefix="/api/cell",
    tags=["Cellular Database"]
)


# ============================================================
# REQUEST MODELS
# ============================================================

class CellTowerUpdatePayload(BaseModel):
    mcc: int
    mnc: int
    tac: int
    cell_id: int
    latitude: float
    longitude: float
    range: float
    technology: str


class NeighborEstimate(BaseModel):
    cell_id: int
    lac: int
    rssi: int


class CellEstimatePayload(BaseModel):
    mcc: int
    mnc: int
    tac: int
    cell_id: int
    neighbors: Optional[List[NeighborEstimate]] = None


# ============================================================
# OPENCELLID CONFIGURATION
# ============================================================

OPENCELLID_API_KEY = os.getenv("OPENCELLID_API_KEY")

OPENCELLID_URL = "https://opencellid.org/cell/get"


# ============================================================
# INDIA DATABASE LOOKUP
# ============================================================

def lookup_india_database(
    db: Session,
    mcc: int,
    mnc: int,
    tac: int,
    cell_id: int
):
    """
    Search the 1.8M+ India cell tower database.

    CSV mapping:
        lac  -> tac
        cid  -> cell_id
        long -> longitude
        lat  -> latitude
    """

    query = text("""
        SELECT
            radio,
            mcc,
            mnc,
            lac,
            cid,
            latitude,
            longitude,
            range,
            sample,
            avgsignal
        FROM india_cell_towers
        WHERE mcc = :mcc
          AND mnc = :mnc
          AND lac = :tac
          AND cid = :cell_id
        ORDER BY sample DESC NULLS LAST
        LIMIT 1
    """)

    result = db.execute(
        query,
        {
            "mcc": mcc,
            "mnc": mnc,
            "tac": tac,
            "cell_id": cell_id
        }
    ).mappings().first()

    if not result:
        return None

    return {
        "radio": result["radio"],
        "latitude": float(result["latitude"]),
        "longitude": float(result["longitude"]),
        "range": float(result["range"] or 0),
        "sample": int(result["sample"] or 0),
        "avgsignal": int(result["avgsignal"] or 0)
    }


# ============================================================
# OPENCELLID LOOKUP
# ============================================================

def lookup_opencellid(
    mcc: int,
    mnc: int,
    tac: int,
    cell_id: int
):
    if not OPENCELLID_API_KEY:
        print("OpenCelliD API key is not configured.")
        return None

    params = {
        "key": OPENCELLID_API_KEY,
        "mcc": mcc,
        "mnc": mnc,
        "lac": tac,
        "cellid": cell_id,
        "radio": "LTE",
        "format": "json"
    }

    url = OPENCELLID_URL + "?" + urllib.parse.urlencode(params)

    try:
        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": "HybridDeviceLocator/1.0"
            }
        )

        with urllib.request.urlopen(request, timeout=10) as response:

            raw_data = response.read().decode("utf-8")

            print(
                f"OpenCelliD response for "
                f"MCC={mcc}, MNC={mnc}, TAC={tac}, "
                f"CellID={cell_id}: {raw_data}"
            )

            data = json.loads(raw_data)

            if not isinstance(data, dict):
                return None

            if data.get("error"):
                print(
                    f"OpenCelliD error: {data.get('error')}"
                )
                return None

            if data.get("stat") == "fail":
                print(
                    f"OpenCelliD request failed: {data}"
                )
                return None

            latitude = data.get("lat")
            longitude = data.get("lon")

            if latitude is None or longitude is None:
                return None

            return {
                "latitude": float(latitude),
                "longitude": float(longitude),
                "range": float(
                    data.get("range", 0) or 0
                ),
                "radio": data.get("radio", "LTE")
            }

    except urllib.error.HTTPError as e:

        print(
            f"OpenCelliD HTTP error "
            f"{e.code}: {e.reason}"
        )

        return None

    except urllib.error.URLError as e:

        print(
            f"OpenCelliD network error: {e}"
        )

        return None

    except Exception as e:

        print(
            f"Unexpected OpenCelliD error: {e}"
        )

        return None


# ============================================================
# REGISTER / UPDATE LOCAL CELL TOWER
# ============================================================

@router.post(
    "/update",
    status_code=status.HTTP_200_OK
)
def update_cell_tower(
    payload: CellTowerUpdatePayload,
    db: Session = Depends(get_db)
):

    tower = db.query(CellTower).filter_by(
        mcc=payload.mcc,
        mnc=payload.mnc,
        tac=payload.tac,
        cell_id=payload.cell_id
    ).first()

    if tower:

        tower.latitude = payload.latitude
        tower.longitude = payload.longitude
        tower.range = payload.range
        tower.technology = payload.technology

    else:

        tower = CellTower(
            mcc=payload.mcc,
            mnc=payload.mnc,
            tac=payload.tac,
            cell_id=payload.cell_id,
            latitude=payload.latitude,
            longitude=payload.longitude,
            range=payload.range,
            technology=payload.technology
        )

        db.add(tower)

    db.commit()

    return {
        "status": "success",
        "message": "Cell tower registered successfully"
    }


# ============================================================
# CELL LOCATION ESTIMATION
# ============================================================

@router.post("/estimate")
def estimate_cell_location(
    payload: CellEstimatePayload,
    db: Session = Depends(get_db)
):

    print("\n========================================")
    print("CELLULAR LOCATION REQUEST")
    print(f"MCC: {payload.mcc}")
    print(f"MNC: {payload.mnc}")
    print(f"TAC: {payload.tac}")
    print(f"Cell ID: {payload.cell_id}")
    print("========================================")

    # ========================================================
    # STEP 1: INDIA DATABASE
    # ========================================================

    print("Searching India cell database...")

    india_cell = lookup_india_database(
        db=db,
        mcc=payload.mcc,
        mnc=payload.mnc,
        tac=payload.tac,
        cell_id=payload.cell_id
    )

    if india_cell:

        print(
            "INDIA DATABASE: Cell tower found."
        )

        accuracy = india_cell["range"]

        if accuracy <= 0:
            accuracy = 1000.0

        return {
            "latitude": india_cell["latitude"],
            "longitude": india_cell["longitude"],
            "accuracy": accuracy,
            "source": "INDIA_CELL_DATABASE",
            "method": "CELL_ID_LOOKUP",
            "radio": india_cell["radio"],
            "samples": india_cell["sample"]
        }

    print(
        "INDIA DATABASE: Cell tower not found."
    )

    # ========================================================
    # STEP 2: OLD LOCAL DATABASE
    # ========================================================

    tower = db.query(CellTower).filter_by(
        mcc=payload.mcc,
        mnc=payload.mnc,
        tac=payload.tac,
        cell_id=payload.cell_id
    ).first()

    if tower:

        print(
            "LOCAL DATABASE: Cell tower found."
        )

        return {
            "latitude": tower.latitude,
            "longitude": tower.longitude,
            "accuracy": tower.range,
            "source": "LOCAL_DATABASE",
            "method": "LOCAL_CELL_TOWER"
        }

    print(
        "LOCAL DATABASE: Cell tower not found."
    )

    # ========================================================
    # STEP 3: OPENCELLID
    # ========================================================

    print("Trying OpenCelliD...")

    open_cell = lookup_opencellid(
        mcc=payload.mcc,
        mnc=payload.mnc,
        tac=payload.tac,
        cell_id=payload.cell_id
    )

    if open_cell:

        print(
            "OpenCelliD: Cell tower found."
        )

        accuracy = open_cell["range"]

        if accuracy <= 0:
            accuracy = 1000.0

        return {
            "latitude": open_cell["latitude"],
            "longitude": open_cell["longitude"],
            "accuracy": accuracy,
            "source": "OPENCELLID",
            "method": "OPENCELLID_CELL_LOOKUP",
            "radio": open_cell["radio"]
        }

    print(
        "OpenCelliD: Cell tower not found."
    )

    # ========================================================
    # STEP 4: NO CELLULAR LOCATION AVAILABLE
    # ========================================================

    print(
        "Cell could not be resolved "
        "from the available databases."
    )

    return {
        "latitude": None,
        "longitude": None,
        "accuracy": None,
        "source": "CELL_TOWER",
        "method": "CELL_NOT_FOUND",
        "message": (
            "Cell tower was not found in the "
            "India database or OpenCelliD."
        )
    }