from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_sqlalchemy import SQLAlchemy
import os
import math
from datetime import datetime

from config import Config
from database import db, init_db, Device, Tower, LocationUpdate, NeighboringCell
from trilateration import run_trilateration

# Paths configuration to tie Flask with the Dashboard directory
base_dir = os.path.abspath(os.path.dirname(__file__))
template_dir = os.path.join(os.path.dirname(base_dir), 'Dashboard', 'templates')
static_dir = os.path.join(os.path.dirname(base_dir), 'Dashboard', 'static')

app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)
app.config.from_object(Config)

# Initialize Database
init_db(app)

# Helper function: Haversine distance in kilometers
def haversine_distance(lat1, lon1, lat2, lon2):
    if None in (lat1, lon1, lat2, lon2):
        return 0.0
    R = 6371.0 # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

# ----------------- WEB PAGES -----------------
@app.route('/')
def index():
    """Serves the main tracking dashboard page."""
    return render_template('index.html')

# ----------------- REST APIs -----------------

@app.route('/api/health', methods=['GET'])
def health():
    """Service health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'database': 'connected'
    })

def resolve_device_id():
    phone_number = request.args.get('phone_number')
    if phone_number:
        device = Device.query.filter_by(phone_number=phone_number).first()
        if device:
            return device.device_id, None
        return None, f"No device registered with phone number {phone_number}"
    
    device_id = request.args.get('device_id', 'android_test_01')
    return device_id, None

@app.route('/api/location', methods=['POST'])
def add_location():
    """
    POST /api/location
    Receives tracking updates from the Android client or simulation runner.
    """
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid JSON payload'}), 400

    device_id = data.get('device_id')
    phone_number = data.get('phone_number')
    timestamp = data.get('timestamp')

    if not device_id or not timestamp:
        return jsonify({'error': 'Missing required fields: device_id, timestamp'}), 400

    # Ensure device is registered
    if phone_number:
        other_devices = Device.query.filter(Device.phone_number == phone_number, Device.device_id != device_id).all()
        for other in other_devices:
            other.phone_number = None
        db.session.commit()

    device = Device.query.filter_by(device_id=device_id).first()
    if not device:
        registered_count = Device.query.count()
        if registered_count >= 10:
            alternative_servers = [
                "http://server2.telelocate.in:5000/",
                "http://server3.telelocate.in:5000/",
                "http://server4.telelocate.in:5000/"
            ]
            return jsonify({
                'error': 'Server capacity reached (max 10 devices). Please switch to an available server.',
                'code': 'CAPACITY_REACHED',
                'alternative_servers': alternative_servers
            }), 403

        device = Device(
            device_id=device_id,
            device_name=data.get('device_name', f'Device {device_id[:6]}'),
            phone_number=phone_number
        )
        db.session.add(device)
        db.session.commit()
    else:
        if phone_number and device.phone_number != phone_number:
            device.phone_number = phone_number
            db.session.commit()

    gps_data = data.get('gps', {})
    net_data = data.get('network', {})
    neighbors_data = data.get('neighbors', [])

    gps_lat = gps_data.get('lat')
    gps_lon = gps_data.get('lon')
    gps_accuracy = gps_data.get('accuracy')
    gps_speed = gps_data.get('speed')

    net_type = net_data.get('type')
    battery = net_data.get('battery')
    cell_id = net_data.get('cell_id')
    lac = net_data.get('lac')
    mcc = net_data.get('mcc')
    mnc = net_data.get('mnc')
    rssi = net_data.get('rssi')

    # Gather towers for trilateration
    towers_for_trilateration = []
    
    # 1. Main tower details
    if cell_id and lac and mcc and mnc:
        main_tower = Tower.query.filter_by(cell_id=cell_id, lac=lac, mcc=mcc, mnc=mnc).first()
        if not main_tower:
            if gps_lat and gps_lon:
                carrier_name = "Jio India" if mcc == 405 or (mcc == 404 and mnc == 84) else "Airtel India" if mcc == 404 else "Cell Tower"
                main_tower = Tower(
                    cell_id=cell_id,
                    lac=lac,
                    mcc=mcc,
                    mnc=mnc,
                    latitude=gps_lat,
                    longitude=gps_lon,
                    carrier=f"{carrier_name} (dynamic)"
                )
                db.session.add(main_tower)
                db.session.commit()
                print(f"Dynamically learned new cell tower: {cell_id} in Karnataka.")
        
        if main_tower:
            towers_for_trilateration.append({
                'latitude': main_tower.latitude,
                'longitude': main_tower.longitude,
                'rssi': rssi
            })
            
    # 2. Neighboring towers details
    for neighbor in neighbors_data:
        n_cell_id = neighbor.get('cell_id')
        n_lac = neighbor.get('lac')
        # Neighboring cells usually share the same MCC/MNC as the main network connection
        if n_cell_id and n_lac:
            n_tower = Tower.query.filter_by(cell_id=n_cell_id, lac=n_lac, mcc=mcc, mnc=mnc).first()
            if n_tower:
                towers_for_trilateration.append({
                    'latitude': n_tower.latitude,
                    'longitude': n_tower.longitude,
                    'rssi': neighbor.get('rssi')
                })

    # Run cellular trilateration using NumPy/SciPy
    est_lat, est_lon, est_accuracy = None, None, None
    if towers_for_trilateration:
        try:
            est_lat, est_lon, est_accuracy = run_trilateration(
                towers_for_trilateration,
                app.config['PATH_LOSS_A'],
                app.config['PATH_LOSS_ETA']
            )
        except Exception as e:
            app.logger.error(f"Error during trilateration calculation: {e}")

    # Create location update record
    update = LocationUpdate(
        device_id=device_id,
        timestamp=timestamp,
        gps_lat=gps_lat,
        gps_lon=gps_lon,
        gps_accuracy=gps_accuracy,
        gps_speed=gps_speed,
        network_type=net_type,
        battery_level=battery,
        cell_id=cell_id,
        lac=lac,
        mcc=mcc,
        mnc=mnc,
        rssi=rssi,
        est_lat=est_lat,
        est_lon=est_lon,
        est_accuracy=est_accuracy,
        is_online=data.get('is_online', True)
    )
    db.session.add(update)
    db.session.flush() # Populate update.id for referencing

    # Add neighboring cells details
    for n in neighbors_data:
        n_cell_id = n.get('cell_id')
        n_lac = n.get('lac')
        n_rssi = n.get('rssi')
        if n_cell_id and n_lac and n_rssi:
            neighbor_record = NeighboringCell(
                update_id=update.id,
                cell_id=n_cell_id,
                lac=n_lac,
                rssi=n_rssi
            )
            db.session.add(neighbor_record)

    db.session.commit()

    return jsonify({
        'status': 'success',
        'update_id': update.id,
        'trilateration': {
            'lat': est_lat,
            'lon': est_lon,
            'accuracy': est_accuracy,
            'towers_used': len(towers_for_trilateration)
        }
    }), 201

@app.route('/api/latest', methods=['GET'])
def get_latest():
    """GET /api/latest?device_id=device_id or ?phone_number=phone_number"""
    device_id, error_msg = resolve_device_id()
    if error_msg:
        return jsonify({'error': error_msg}), 404
        
    update = LocationUpdate.query.filter_by(device_id=device_id).order_by(LocationUpdate.timestamp.desc()).first()
    if not update:
        return jsonify({'error': f'No updates found for device {device_id}'}), 404
    
    return jsonify(update.to_dict())

@app.route('/api/history', methods=['GET'])
def get_history():
    """GET /api/history?device_id=device_id&limit=100&start_time=ts&end_time=ts"""
    device_id, error_msg = resolve_device_id()
    if error_msg:
        return jsonify({'error': error_msg}), 404
        
    limit = int(request.args.get('limit', 100))
    start_time = request.args.get('start_time')
    end_time = request.args.get('end_time')

    query = LocationUpdate.query.filter_by(device_id=device_id)

    if start_time:
        query = query.filter(LocationUpdate.timestamp >= int(start_time))
    if end_time:
        query = query.filter(LocationUpdate.timestamp <= int(end_time))

    # Get history sorted in ascending order for drawing trails chronological order
    updates = query.order_by(LocationUpdate.timestamp.asc()).limit(limit).all()
    
    return jsonify([u.to_dict() for u in updates])

@app.route('/api/cellinfo', methods=['GET'])
def get_cellinfo():
    """GET /api/cellinfo - Get all simulated cell tower coordinate objects."""
    towers = Tower.query.all()
    return jsonify([t.to_dict() for t in towers])

@app.route('/api/statistics', methods=['GET'])
def get_statistics():
    """GET /api/statistics?device_id=device_id"""
    device_id, error_msg = resolve_device_id()
    if error_msg:
        return jsonify({'error': error_msg}), 404
        
    updates = LocationUpdate.query.filter_by(device_id=device_id).order_by(LocationUpdate.timestamp.asc()).all()

    if not updates:
        return jsonify({
            'distance_km': 0.0,
            'avg_speed_kmh': 0.0,
            'max_speed_kmh': 0.0,
            'avg_rssi': 0,
            'avg_gps_accuracy': 0.0,
            'avg_visible_towers': 0,
            'update_frequency_sec': 0
        })

    # Calculations
    total_distance = 0.0
    speeds = []
    rssi_values = []
    gps_acc_values = []
    visible_towers_counts = []
    intervals = []

    for i in range(len(updates)):
        u = updates[i]
        # Speed (from GPS telemetry)
        if u.gps_speed is not None:
            # m/s to km/h conversion
            speeds.append(u.gps_speed * 3.6)
        
        # Cumulative distance
        if i > 0:
            prev = updates[i-1]
            dist = haversine_distance(prev.gps_lat, prev.gps_lon, u.gps_lat, u.gps_lon)
            total_distance += dist
            
            # Update frequency interval
            dt = (u.timestamp - prev.timestamp) / 1000.0 # to seconds
            if dt > 0 and dt < 3600: # filter out long offline gaps
                intervals.append(dt)

        # RSSI values
        if u.rssi is not None:
            rssi_values.append(u.rssi)
        
        # GPS accuracy
        if u.gps_accuracy is not None:
            gps_acc_values.append(u.gps_accuracy)

        # Count active towers used for this update (1 main + neighbors count)
        towers_count = 0
        if u.cell_id is not None:
            towers_count += 1
        towers_count += len(u.neighbors)
        visible_towers_counts.append(towers_count)

    avg_speed = sum(speeds) / len(speeds) if speeds else 0.0
    max_speed = max(speeds) if speeds else 0.0
    avg_rssi = sum(rssi_values) / len(rssi_values) if rssi_values else 0
    avg_gps_acc = sum(gps_acc_values) / len(gps_acc_values) if gps_acc_values else 0.0
    avg_towers = sum(visible_towers_counts) / len(visible_towers_counts) if visible_towers_counts else 0
    avg_interval = sum(intervals) / len(intervals) if intervals else 0.0

    return jsonify({
        'distance_km': round(total_distance, 3),
        'avg_speed_kmh': round(avg_speed, 2),
        'max_speed_kmh': round(max_speed, 2),
        'avg_rssi': int(avg_rssi),
        'avg_gps_accuracy': round(avg_gps_acc, 2),
        'avg_visible_towers': round(avg_towers, 1),
        'update_frequency_sec': round(avg_interval, 1)
    })

if __name__ == '__main__':
    # When run directly, start the Flask web server
    app.run(host=app.config['HOST'], port=app.config['PORT'], debug=app.config['DEBUG'])
