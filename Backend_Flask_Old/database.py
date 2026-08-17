from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

db = SQLAlchemy()

class Device(db.Model):
    __tablename__ = 'devices'
    device_id = db.Column(db.String(100), primary_key=True)
    device_name = db.Column(db.String(100), nullable=False)
    phone_number = db.Column(db.String(30), unique=True, nullable=True)
    registered_at = db.Column(db.DateTime, default=datetime.utcnow)

    updates = db.relationship('LocationUpdate', backref='device', lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        return {
            'device_id': self.device_id,
            'device_name': self.device_name,
            'phone_number': self.phone_number,
            'registered_at': self.registered_at.isoformat() if self.registered_at else None
        }

class Tower(db.Model):
    __tablename__ = 'towers'
    cell_id = db.Column(db.Integer, primary_key=True)
    lac = db.Column(db.Integer, primary_key=True)
    mcc = db.Column(db.Integer, primary_key=True)
    mnc = db.Column(db.Integer, primary_key=True)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    carrier = db.Column(db.String(100), nullable=True)

    def to_dict(self):
        return {
            'cell_id': self.cell_id,
            'lac': self.lac,
            'mcc': self.mcc,
            'mnc': self.mnc,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'carrier': self.carrier
        }

class LocationUpdate(db.Model):
    __tablename__ = 'location_updates'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id = db.Column(db.String(100), db.ForeignKey('devices.device_id'), nullable=False)
    timestamp = db.Column(db.BigInteger, nullable=False)
    gps_lat = db.Column(db.Float, nullable=True)
    gps_lon = db.Column(db.Float, nullable=True)
    gps_accuracy = db.Column(db.Float, nullable=True)
    gps_speed = db.Column(db.Float, nullable=True)
    network_type = db.Column(db.String(20), nullable=True)
    battery_level = db.Column(db.Integer, nullable=True)
    
    # Primary cell info
    cell_id = db.Column(db.Integer, nullable=True)
    lac = db.Column(db.Integer, nullable=True)
    mcc = db.Column(db.Integer, nullable=True)
    mnc = db.Column(db.Integer, nullable=True)
    rssi = db.Column(db.Integer, nullable=True)

    # Server estimates
    est_lat = db.Column(db.Float, nullable=True)
    est_lon = db.Column(db.Float, nullable=True)
    est_accuracy = db.Column(db.Float, nullable=True)
    is_online = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    neighbors = db.relationship('NeighboringCell', backref='update', lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        return {
            'id': self.id,
            'device_id': self.device_id,
            'phone_number': self.device.phone_number if self.device else None,
            'timestamp': self.timestamp,
            'gps': {
                'lat': self.gps_lat,
                'lon': self.gps_lon,
                'accuracy': self.gps_accuracy,
                'speed': self.gps_speed
            } if self.gps_lat is not None else None,
            'network': {
                'type': self.network_type,
                'battery': self.battery_level,
                'cell_id': self.cell_id,
                'lac': self.lac,
                'mcc': self.mcc,
                'mnc': self.mnc,
                'rssi': self.rssi
            } if self.cell_id is not None else None,
            'estimate': {
                'lat': self.est_lat,
                'lon': self.est_lon,
                'accuracy': self.est_accuracy
            } if self.est_lat is not None else None,
            'is_online': self.is_online,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'neighbors': [n.to_dict() for n in self.neighbors]
        }

class NeighboringCell(db.Model):
    __tablename__ = 'neighboring_cells'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    update_id = db.Column(db.Integer, db.ForeignKey('location_updates.id'), nullable=False)
    cell_id = db.Column(db.Integer, nullable=False)
    lac = db.Column(db.Integer, nullable=False)
    rssi = db.Column(db.Integer, nullable=False)

    def to_dict(self):
        return {
            'cell_id': self.cell_id,
            'lac': self.lac,
            'rssi': self.rssi
        }

def init_db(app):
    """Initializes the database schema and seeds the default values if needed."""
    db.init_app(app)
    with app.app_context():
        # Check if we need to create directories
        db_path = app.config.get('DEFAULT_DB_PATH')
        if db_path and not os.path.exists(os.path.dirname(db_path)):
            os.makedirs(os.path.dirname(db_path), exist_ok=True)

        db.create_all()
        seed_data(app)

def seed_data(app):
    """Populates default tracked device and simulated cell towers in the database."""
    # Seed device if not exists
    if not Device.query.filter_by(device_id='android_test_01').first():
        dev = Device(device_id='android_test_01', device_name='Demo Android Device', phone_number='+15550199')
        db.session.add(dev)

    # Seed towers if empty
    if Tower.query.count() == 0:
        towers = [
            Tower(cell_id=1001, lac=100, mcc=404, mnc=45, latitude=12.9300, longitude=77.5410, carrier='Jio Banashankari 2nd Stage'),
            Tower(cell_id=1002, lac=100, mcc=405, mnc=840, latitude=12.9210, longitude=77.5510, carrier='Airtel Banashankari 3rd Stage'),
            Tower(cell_id=1003, lac=100, mcc=404, mnc=45, latitude=12.9150, longitude=77.5380, carrier='Jio Kathriguppe'),
            Tower(cell_id=1004, lac=100, mcc=405, mnc=840, latitude=12.9350, longitude=77.5550, carrier='Airtel Girinagar'),
            Tower(cell_id=1005, lac=100, mcc=404, mnc=45, latitude=12.9260, longitude=77.5280, carrier='Jio Padmanabhanagar'),
            Tower(cell_id=1006, lac=100, mcc=405, mnc=840, latitude=12.9420, longitude=77.5420, carrier='Airtel Hanumanthanagar')
        ]
        for t in towers:
            db.session.add(t)
        db.session.commit()
        print("Database seeded successfully with simulated cell towers.")
    else:
        db.session.commit()
