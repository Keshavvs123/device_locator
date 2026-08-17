import sys
import os
import unittest
import json
import math

# Append Backend path to import modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../Backend')))

from app import app, db, haversine_distance
from database import Tower, Device, LocationUpdate, NeighboringCell
from trilateration import rssi_to_distance, latlon_to_meters, meters_to_latlon, run_trilateration

class LocalizationSystemTests(unittest.TestCase):
    
    def setUp(self):
        """Set up database for API testing and clean state."""
        app.config['TESTING'] = True
        self.app_client = app.test_client()
        
        with app.app_context():
            # Clear tables to ensure test isolation
            db.session.query(NeighboringCell).delete()
            db.session.query(LocationUpdate).delete()
            db.session.query(Device).delete()
            db.session.query(Tower).delete()
            db.session.commit()
            
            # Seed mock towers
            t1 = Tower(cell_id=1001, lac=100, mcc=310, mnc=260, latitude=37.7800, longitude=-122.4120, carrier='T-Mobile')
            t2 = Tower(cell_id=1002, lac=100, mcc=310, mnc=260, latitude=37.7710, longitude=-122.4220, carrier='T-Mobile')
            t3 = Tower(cell_id=1003, lac=100, mcc=310, mnc=260, latitude=37.7650, longitude=-122.4080, carrier='T-Mobile')
            db.session.add_all([t1, t2, t3])
            db.session.commit()

    def tearDown(self):
        with app.app_context():
            db.session.query(NeighboringCell).delete()
            db.session.query(LocationUpdate).delete()
            db.session.query(Device).delete()
            db.session.query(Tower).delete()
            db.session.commit()

    def test_haversine_distance(self):
        """Test the Haversine distance formula with known coordinates."""
        # Distance from SF (37.7749, -122.4194) to Oakland (37.8044, -122.2711) is approx 13.4 km
        d = haversine_distance(37.7749, -122.4194, 37.8044, -122.2711)
        self.assertAlmostEqual(d, 13.4, delta=0.5)

    def test_rssi_to_distance_mapping(self):
        """Verify signal attenuation log conversion to distance in meters."""
        # High RSSI (strong signal) => small distance
        d_close = rssi_to_distance(-50, A=-45.0, eta=3.0)
        # Low RSSI (weak signal) => large distance
        d_far = rssi_to_distance(-95, A=-45.0, eta=3.0)
        
        self.assertTrue(d_close < d_far)
        self.assertAlmostEqual(d_close, 1.46, delta=0.1)
        self.assertAlmostEqual(d_far, 46.42, delta=0.5)

    def test_coordinates_planar_conversions(self):
        """Test conversion from spherical coordinates (lat/lon) to planar (meters) and back."""
        lat_ref, lon_ref = 37.7749, -122.4194
        target_lat, target_lon = 37.7800, -122.4120
        
        # Convert to local meters
        x, y = latlon_to_meters(target_lat, target_lon, lat_ref, lon_ref)
        
        # Convert back
        lat_back, lon_back = meters_to_latlon(x, y, lat_ref, lon_ref)
        
        self.assertAlmostEqual(lat_back, target_lat, places=5)
        self.assertAlmostEqual(lon_back, target_lon, places=5)

    def test_trilateration_calculation(self):
        """Run trilateration with exact coordinates and signal distances."""
        # Seeding towers around a known center (37.7749, -122.4194)
        towers = [
            {'latitude': 37.7800, 'longitude': -122.4120, 'rssi': -70}, # close
            {'latitude': 37.7710, 'longitude': -122.4220, 'rssi': -65}, # closer
            {'latitude': 37.7650, 'longitude': -122.4080, 'rssi': -82}  # further
        ]
        
        lat_est, lon_est, acc_est = run_trilateration(towers, path_loss_a=-45.0, path_loss_eta=3.0)
        
        self.assertIsNotNone(lat_est)
        self.assertIsNotNone(lon_est)
        # Estimation should fall within a reasonable bounding box of the towers
        self.assertTrue(37.7600 < lat_est < 37.7900)
        self.assertTrue(-122.4300 < lon_est < -122.4000)
        self.assertTrue(acc_est > 0)

    def test_api_health_endpoint(self):
        """Test the health check REST endpoint."""
        response = self.app_client.get('/api/health')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'healthy')

    def test_api_location_upload_and_trilateration_flow(self):
        """Test posting location telemetry to /api/location and receiving estimations."""
        payload = {
            "device_id": "android_test_01",
            "device_name": "Test Runner Emulator",
            "phone_number": "+15550199",
            "timestamp": 1699999999000,
            "gps": {
                "lat": 37.7749,
                "lon": -122.4194,
                "accuracy": 4.5,
                "speed": 0.0
            },
            "network": {
                "type": "4G",
                "battery": 90,
                "cell_id": 1001,
                "lac": 100,
                "mcc": 310,
                "mnc": 260,
                "rssi": -65
            },
            "neighbors": [
                {"cell_id": 1002, "lac": 100, "rssi": -72},
                {"cell_id": 1003, "lac": 100, "rssi": -85}
            ]
        }

        # Post data
        response = self.app_client.post(
            '/api/location',
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')
        self.assertIsNotNone(data['trilateration']['lat'])
        self.assertEqual(data['trilateration']['towers_used'], 3)

        # Retrieve latest telemetry by device ID
        resp_latest = self.app_client.get('/api/latest?device_id=android_test_01')
        self.assertEqual(resp_latest.status_code, 200)
        latest_data = json.loads(resp_latest.data)
        self.assertEqual(latest_data['device_id'], 'android_test_01')
        self.assertEqual(latest_data['network']['cell_id'], 1001)

        # Retrieve latest telemetry by phone number
        resp_phone = self.app_client.get('/api/latest?phone_number=%2B15550199')
        self.assertEqual(resp_phone.status_code, 200)
        phone_data = json.loads(resp_phone.data)
        self.assertEqual(phone_data['device_id'], 'android_test_01')
        self.assertEqual(phone_data['phone_number'], '+15550199')

    def test_api_device_registration_limit(self):
        """Verify that registering more than 10 unique devices returns 403 Forbidden with alternatives."""
        with app.app_context():
            # Seed 10 devices
            for i in range(10):
                d = Device(device_id=f"device_{i}", device_name=f"Device {i}", phone_number=f"+91987654320{i}")
                db.session.add(d)
            db.session.commit()

        # Try to register the 11th device
        payload = {
            "device_id": "device_11",
            "device_name": "Device 11",
            "phone_number": "+919876543211",
            "timestamp": 1699999999000,
            "gps": {"lat": 12.925, "lon": 77.546}
        }
        
        response = self.app_client.post(
            '/api/location',
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 403)
        data = json.loads(response.data)
        self.assertEqual(data['code'], 'CAPACITY_REACHED')
        self.assertIn('alternative_servers', data)
        self.assertEqual(len(data['alternative_servers']), 3)

if __name__ == '__main__':
    unittest.main()
