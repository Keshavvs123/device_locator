import math
import os

from typing import List, Tuple, Optional

import httpx
import numpy as np

from scipy.optimize import minimize

from sqlalchemy.orm import Session

from app.models.models import CellTower


# ============================================================
# RSSI -> DISTANCE
# ============================================================

def rssi_to_distance(
    rssi: int,
    A: float = -45.0,
    eta: float = 3.0
) -> float:

    """
    Estimate distance from RSSI using
    a log-distance path loss model.

    This is an approximation only.
    Cellular signal strength is affected by:
    walls, terrain, antenna orientation,
    network load and many other factors.
    """

    if rssi >= 0:
        return 1.0

    distance = 10.0 ** (
        (A - rssi) /
        (10.0 * eta)
    )

    return max(
        distance,
        10.0
    )


# ============================================================
# RSRP -> DISTANCE
# ============================================================

def rsrp_to_distance(
    rsrp: int
) -> float:

    """
    Rough LTE RSRP distance approximation.

    RSRP is generally more useful for LTE
    positioning than raw RSSI.

    This is intentionally conservative because
    RSRP does NOT directly provide true distance.
    """

    if rsrp >= 0:
        return 1000.0

    # Typical cellular approximation.
    #
    # Stronger RSRP -> smaller estimated distance.

    reference = -70.0

    exponent = (
        (reference - rsrp) /
        25.0
    )

    distance = (
        500.0 *
        (10.0 ** exponent)
    )

    return max(
        100.0,
        min(
            distance,
            50000.0
        )
    )


# ============================================================
# LAT/LON -> METERS
# ============================================================

def latlon_to_meters(
    lat: float,
    lon: float,
    lat_ref: float,
    lon_ref: float
) -> Tuple[float, float]:

    R = 6378137.0

    d_lat = math.radians(
        lat - lat_ref
    )

    d_lon = math.radians(
        lon - lon_ref
    )

    x = (
        d_lon *
        R *
        math.cos(
            math.radians(lat_ref)
        )
    )

    y = (
        d_lat *
        R
    )

    return x, y


# ============================================================
# METERS -> LAT/LON
# ============================================================

def meters_to_latlon(
    x: float,
    y: float,
    lat_ref: float,
    lon_ref: float
) -> Tuple[float, float]:

    R = 6378137.0

    lat = (
        lat_ref +
        math.degrees(
            y / R
        )
    )

    lon = (
        lon_ref +
        math.degrees(
            x /
            (
                R *
                math.cos(
                    math.radians(lat_ref)
                )
            )
        )
    )

    return lat, lon


# ============================================================
# TRILATERATION
# ============================================================

def run_trilateration(
    towers: List[dict]
) -> Optional[
    Tuple[float, float, float]
]:

    if len(towers) < 3:
        return None


    lat_ref = towers[0]["latitude"]

    lon_ref = towers[0]["longitude"]


    points = []

    distances = []


    for tower in towers:

        x, y = latlon_to_meters(

            tower["latitude"],

            tower["longitude"],

            lat_ref,

            lon_ref
        )

        points.append(
            (x, y)
        )

        distances.append(
            tower["distance"]
        )


    points = np.array(
        points,
        dtype=float
    )

    distances = np.array(
        distances,
        dtype=float
    )


    def objective(position):

        x_est, y_est = position

        residuals = (

            np.sqrt(

                (
                    points[:, 0]
                    - x_est
                ) ** 2

                +

                (
                    points[:, 1]
                    - y_est
                ) ** 2

            )

            - distances
        )


        return float(
            np.sum(
                residuals ** 2
            )
        )


    initial_guess = np.mean(
        points,
        axis=0
    )


    try:

        result = minimize(

            objective,

            initial_guess,

            method="L-BFGS-B"
        )

    except Exception as e:

        print(
            "Trilateration failed:",
            e
        )

        return None


    if not result.success:
        return None


    x_opt, y_opt = result.x


    lat_opt, lon_opt = (
        meters_to_latlon(

            x_opt,

            y_opt,

            lat_ref,

            lon_ref
        )
    )


    residuals = (

        np.sqrt(

            (
                points[:, 0]
                - x_opt
            ) ** 2

            +

            (
                points[:, 1]
                - y_opt
            ) ** 2

        )

        - distances
    )


    uncertainty = float(
        np.std(
            residuals
        )
    )


    uncertainty = max(
        uncertainty,
        100.0
    )


    return (
        lat_opt,
        lon_opt,
        uncertainty
    )


# ============================================================
# OPENCELLID
# ============================================================

def fetch_opencellid_tower(
    mcc: int,
    mnc: int,
    tac: int,
    cell_id: int
) -> Optional[dict]:

    api_key = os.getenv(
        "OPENCELLID_API_KEY"
    )


    if not api_key:
        return None


    url = (
        "https://opencellid.org/cell/get"
    )


    params = {

        "key":
            api_key,

        "mcc":
            mcc,

        "mnc":
            mnc,

        "lac":
            tac,

        "cellid":
            cell_id,

        "format":
            "json"
    }


    try:

        with httpx.Client(
            timeout=5.0
        ) as client:

            response = client.get(
                url,
                params=params
            )


        if response.status_code != 200:
            return None


        data = response.json()


        if (
            "lat" not in data
            or "lon" not in data
        ):

            return None


        return {

            "latitude":
                float(data["lat"]),

            "longitude":
                float(data["lon"]),

            "range":
                float(
                    data.get(
                        "range",
                        1000.0
                    )
                ),

            "technology":
                "LTE"
        }


    except Exception as e:

        print(
            "OpenCellID API query failed:",
            e
        )

        return None


# ============================================================
# SIGNAL DISTANCE
# ============================================================

def calculate_signal_distance(
    rssi: int,
    rsrp: int
) -> float:

    # Prefer LTE RSRP

    if (
        rsrp is not None
        and rsrp < 0
    ):

        return rsrp_to_distance(
            rsrp
        )


    # Otherwise RSSI

    if (
        rssi is not None
        and rssi < 0
    ):

        return rssi_to_distance(
            rssi
        )


    # Unknown signal

    return 5000.0


# ============================================================
# ESTIMATE CELLULAR LOCATION
# ============================================================

def estimate_cellular_location(

    db: Session,

    mcc: int,

    mnc: int,

    tac: int,

    cell_id: int,

    serving_rssi: int = -100,

    serving_rsrp: int = 0,

    neighbors: Optional[
        List[dict]
    ] = None

) -> Tuple[
    Optional[float],
    Optional[float],
    Optional[float],
    str
]:

    """
    Estimate cellular position.

    Priority:

    1. Serving tower + known neighbors
    2. Known neighboring towers
    3. OpenCellID serving tower
    4. Single known tower

    IMPORTANT:

    Cellular positioning is approximate.
    It is not a replacement for GPS.
    """

    if neighbors is None:
        neighbors = []


    # ========================================================
    # 1. TRY SERVING TOWER
    # ========================================================

    serving_tower = db.query(
        CellTower
    ).filter_by(

        mcc=mcc,

        mnc=mnc,

        tac=tac,

        cell_id=cell_id

    ).first()


    # ========================================================
    # 2. IF SERVING CELL UNKNOWN,
    #    TRY OPENCELLID
    # ========================================================

    if not serving_tower:

        api_tower = (
            fetch_opencellid_tower(

                mcc,

                mnc,

                tac,

                cell_id
            )
        )


        if api_tower:

            serving_tower = CellTower(

                mcc=mcc,

                mnc=mnc,

                tac=tac,

                cell_id=cell_id,

                latitude=
                    api_tower["latitude"],

                longitude=
                    api_tower["longitude"],

                range=
                    api_tower["range"],

                technology=
                    api_tower["technology"]
            )


            db.add(
                serving_tower
            )

            db.commit()

            db.refresh(
                serving_tower
            )


    # ========================================================
    # 3. FIND KNOWN NEIGHBOR TOWERS
    # ========================================================

    matched_neighbors = []


    for neighbor in neighbors:

        neighbor_cell_id = (
            neighbor.get(
                "cell_id",
                0
            )
        )

        neighbor_tac = (
            neighbor.get(
                "lac",
                tac
            )
        )


        if (
            neighbor_cell_id == 0
        ):
            continue


        tower = db.query(
            CellTower
        ).filter_by(

            mcc=mcc,

            mnc=mnc,

            tac=neighbor_tac,

            cell_id=neighbor_cell_id

        ).first()


        if tower:

            matched_neighbors.append(

                (
                    tower,
                    neighbor
                )
            )


    # ========================================================
    # 4. BUILD TOWER LIST
    # ========================================================

    towers_for_positioning = []


    # Serving tower

    if serving_tower:

        serving_distance = (
            calculate_signal_distance(

                serving_rssi,

                serving_rsrp
            )
        )


        towers_for_positioning.append({

            "tower":
                serving_tower,

            "latitude":
                serving_tower.latitude,

            "longitude":
                serving_tower.longitude,

            "distance":
                serving_distance,

            "signal":
                serving_rsrp
                if serving_rsrp < 0
                else serving_rssi,

            "serving":
                True
        })


    # Neighbor towers

    for tower, neighbor in (
        matched_neighbors
    ):

        neighbor_rssi = (
            neighbor.get(
                "rssi",
                -100
            )
        )


        neighbor_rsrp = (
            neighbor.get(
                "rsrp",
                0
            )
        )


        distance = (
            calculate_signal_distance(

                neighbor_rssi,

                neighbor_rsrp
            )
        )


        towers_for_positioning.append({

            "tower":
                tower,

            "latitude":
                tower.latitude,

            "longitude":
                tower.longitude,

            "distance":
                distance,

            "signal":
                neighbor_rsrp
                if neighbor_rsrp < 0
                else neighbor_rssi,

            "serving":
                False
        })


    # ========================================================
    # 5. NO TOWERS
    # ========================================================

    if not towers_for_positioning:

        return (
            None,
            None,
            None,
            "CELL_NOT_FOUND"
        )


    # ========================================================
    # 6. REMOVE DUPLICATE COORDINATES
    # ========================================================

    unique = {}

    for item in towers_for_positioning:

        key = (

            round(
                item["latitude"],
                6
            ),

            round(
                item["longitude"],
                6
            )
        )

        unique[key] = item


    towers_for_positioning = list(
        unique.values()
    )


    # ========================================================
    # 7. THREE OR MORE TOWERS
    # ========================================================

    if len(
        towers_for_positioning
    ) >= 3:

        result = run_trilateration(

            towers_for_positioning
        )


        if result:

            lat, lon, accuracy = (
                result
            )


            return (

                lat,

                lon,

                accuracy,

                "TRILATERATION"
            )


    # ========================================================
    # 8. WEIGHTED CELLULAR CENTROID
    # ========================================================

    if len(
        towers_for_positioning
    ) >= 2:

        weights = []

        for tower in (
            towers_for_positioning
        ):

            distance = max(
                tower["distance"],
                100.0
            )


            # Inverse-distance weighting.

            weight = (
                1.0 /
                distance
            )


            weights.append(
                weight
            )


        weight_sum = sum(
            weights
        )


        if weight_sum > 0:

            lat_est = (

                sum(

                    weight *
                    tower["latitude"]

                    for weight, tower
                    in zip(
                        weights,
                        towers_for_positioning
                    )
                )

                /

                weight_sum
            )


            lon_est = (

                sum(

                    weight *
                    tower["longitude"]

                    for weight, tower
                    in zip(
                        weights,
                        towers_for_positioning
                    )
                )

                /

                weight_sum
            )


            max_distance = max(

                tower["distance"]

                for tower
                in towers_for_positioning
            )


            accuracy = max(

                max_distance * 1.5,

                500.0
            )


            return (

                lat_est,

                lon_est,

                accuracy,

                "CELL_NEIGHBOR_WEIGHTED"
            )


    # ========================================================
    # 9. SINGLE TOWER
    # ========================================================

    tower = (
        towers_for_positioning[0]
    )


    accuracy = max(

        tower["distance"] * 1.5,

        850.0
    )


    return (

        tower["latitude"],

        tower["longitude"],

        accuracy,

        "NEAREST_TOWER"
    )