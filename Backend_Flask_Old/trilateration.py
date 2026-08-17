import numpy as np
import scipy.optimize
import math

def rssi_to_distance(rssi, A=-45.0, eta=3.0):
    """
    Converts RSSI (dBm) to distance in meters using Log-Distance Path Loss Model.
    Model: RSSI = A - 10 * eta * log10(d) => d = 10^((A - RSSI) / (10 * eta))
    """
    if rssi is None or rssi >= 0:
        return 100.0  # Default fallback if RSSI is invalid
    
    # Calculate distance
    try:
        distance = 10.0 ** ((A - float(rssi)) / (10.0 * eta))
        # Keep distance in a realistic bounds for urban cellular cells (e.g., 5m to 3000m)
        return max(1.0, min(distance, 3000.0))
    except Exception:
        return 100.0

def latlon_to_meters(lat, lon, lat_ref, lon_ref):
    """Converts WGS84 GPS coordinates to local planar coordinates (x, y) in meters."""
    r_earth = 6378137.0  # WGS-84 Earth radius
    d_lat = math.radians(lat - lat_ref)
    d_lon = math.radians(lon - lon_ref)
    
    y = d_lat * r_earth
    x = d_lon * r_earth * math.cos(math.radians(lat_ref))
    return x, y

def meters_to_latlon(x, y, lat_ref, lon_ref):
    """Converts local planar coordinates (x, y) in meters back to WGS84 coordinates."""
    r_earth = 6378137.0
    d_lat = y / r_earth
    d_lon = x / (r_earth * math.cos(math.radians(lat_ref)))
    
    lat = lat_ref + math.degrees(d_lat)
    lon = lon_ref + math.degrees(d_lon)
    return lat, lon

def run_trilateration(towers, path_loss_a=-45.0, path_loss_eta=3.0):
    """
    Performs cellular trilateration for location estimation.
    towers: list of dicts with keys: 'latitude', 'longitude', 'rssi'
    Returns: (estimated_lat, estimated_lon, estimated_accuracy_radius_meters)
    """
    valid_towers = []
    for t in towers:
        if t.get('latitude') is not None and t.get('longitude') is not None and t.get('rssi') is not None:
            valid_towers.append(t)

    n = len(valid_towers)
    if n == 0:
        return None, None, None

    # Calculate distances for each tower
    for t in valid_towers:
        t['distance'] = rssi_to_distance(t['rssi'], path_loss_a, path_loss_eta)

    # Reference coordinate is the first tower (or center)
    lat_ref = valid_towers[0]['latitude']
    lon_ref = valid_towers[0]['longitude']

    if n == 1:
        # Only one tower: estimate is at that tower, accuracy is the signal distance
        return lat_ref, lon_ref, valid_towers[0]['distance']

    if n == 2:
        # Two towers: Weighted average position based on inverse distance weights
        t1, t2 = valid_towers[0], valid_towers[1]
        w1 = 1.0 / max(1.0, t1['distance'])
        w2 = 1.0 / max(1.0, t2['distance'])
        sum_w = w1 + w2
        est_lat = (t1['latitude'] * w1 + t2['latitude'] * w2) / sum_w
        est_lon = (t1['longitude'] * w1 + t2['longitude'] * w2) / sum_w
        # Accuracy is the midpoint distance plus half the distance between towers
        dist_between = rssi_to_distance(-60, path_loss_a, path_loss_eta) # some baseline or actual distance
        dx, dy = latlon_to_meters(t2['latitude'], t2['longitude'], t1['latitude'], t1['longitude'])
        d_actual = math.sqrt(dx*dx + dy*dy)
        est_acc = (t1['distance'] + t2['distance'] + d_actual) / 3.0
        return est_lat, est_lon, max(10.0, est_acc)

    # N >= 3: Full trilateration using NumPy (Linear Least Squares) and SciPy (Nonlinear refinement)
    # Convert all towers to local meters relative to (lat_ref, lon_ref)
    towers_x = []
    towers_y = []
    distances = []
    
    for t in valid_towers:
        x, y = latlon_to_meters(t['latitude'], t['longitude'], lat_ref, lon_ref)
        towers_x.append(x)
        towers_y.append(y)
        distances.append(t['distance'])

    towers_x = np.array(towers_x)
    towers_y = np.array(towers_y)
    distances = np.array(distances)

    # 1. Linear Least Squares for initial guess
    # Subtracting the last equation from the rest:
    # 2*x*(x_n - x_i) + 2*y*(y_n - y_i) = r_i^2 - r_n^2 - (x_i^2 - x_n^2) - (y_i^2 - y_n^2)
    A = []
    b = []
    xn, yn, rn = towers_x[-1], towers_y[-1], distances[-1]
    for i in range(n - 1):
        xi, yi, ri = towers_x[i], towers_y[i], distances[i]
        A.append([2 * (xn - xi), 2 * (yn - yi)])
        b_val = (ri**2 - rn**2) - (xi**2 - xn**2) - (yi**2 - yn**2)
        b.append(b_val)

    A = np.array(A)
    b = np.array(b)

    try:
        # Linear solve
        x0, _, _, _ = np.linalg.lstsq(A, b, rcond=None)
    except Exception:
        # Fallback initial guess: centroid of towers
        x0 = np.array([np.mean(towers_x), np.mean(towers_y)])

    # 2. Non-linear least squares optimization (SciPy)
    # Minimize sum of squared residuals: e_i = sqrt((x-x_i)^2 + (y-y_i)^2) - r_i
    def residuals(coords):
        x, y = coords
        return np.sqrt((towers_x - x)**2 + (towers_y - y)**2) - distances

    try:
        res = scipy.optimize.least_squares(residuals, x0)
        sol_x, sol_y = res.x
    except Exception:
        sol_x, sol_y = x0

    # Convert solution back to lat/lon
    est_lat, est_lon = meters_to_latlon(sol_x, sol_y, lat_ref, lon_ref)

    # Calculate estimated accuracy (root-mean-square of residuals or mean distance)
    # We use the standard deviation of residuals as a proxy for accuracy, minimum 15 meters
    res_val = residuals([sol_x, sol_y])
    rms_residual = np.sqrt(np.mean(res_val**2))
    est_accuracy = max(15.0, float(rms_residual))

    return est_lat, est_lon, est_accuracy
