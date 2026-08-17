-- Seed Data for Real-Time Mobile Localization System
-- Populates default tracked device and simulated cell towers in San Francisco

-- Insert test device
INSERT INTO devices (device_id, device_name, phone_number, registered_at)
VALUES ('android_test_01', 'Demo Android Device', '+15550199', CURRENT_TIMESTAMP)
ON CONFLICT(device_id) DO NOTHING;

-- Insert simulated cell towers in San Francisco
-- Format: cell_id, lac, mcc, mnc, latitude, longitude, carrier
INSERT INTO towers (cell_id, lac, mcc, mnc, latitude, longitude, carrier) VALUES
(1001, 100, 310, 260, 37.7800, -122.4120, 'T-Mobile SF Core'),
(1002, 100, 310, 260, 37.7710, -122.4220, 'T-Mobile SF Market'),
(1003, 100, 310, 260, 37.7650, -122.4080, 'T-Mobile SF Mission'),
(1004, 100, 310, 260, 37.7850, -122.4280, 'T-Mobile SF Pacific Heights'),
(1005, 100, 310, 260, 37.7750, -122.4350, 'T-Mobile SF Fillmore'),
(1006, 100, 310, 260, 37.7900, -122.4050, 'T-Mobile SF Financial District')
ON CONFLICT(cell_id, lac, mcc, mnc) DO NOTHING;
