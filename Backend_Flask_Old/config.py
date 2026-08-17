import os

class Config:
    # Flask settings
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev_secret_key_localization_123')
    DEBUG = os.environ.get('FLASK_DEBUG', 'True').lower() in ('true', '1', 't')
    PORT = int(os.environ.get('PORT', 5000))
    HOST = os.environ.get('HOST', '0.0.0.0')

    # Database settings
    # Default is SQLite inside the project directory, can be overridden by PostgreSQL URL
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    DEFAULT_DB_PATH = os.path.join(os.path.dirname(BASE_DIR), 'Database', 'device_locator.db')
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        f'sqlite:///{DEFAULT_DB_PATH}'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Path Loss Model parameters for Trilateration
    # Signal propagation parameters to convert RSSI (dBm) to distance (meters)
    # Model: RSSI = A - 10 * eta * log10(d) => d = 10^((A - RSSI) / (10 * eta))
    PATH_LOSS_A = float(os.environ.get('PATH_LOSS_A', -45.0))  # Reference signal strength at 1 meter in dBm
    PATH_LOSS_ETA = float(os.environ.get('PATH_LOSS_ETA', 3.0)) # Path loss exponent (typically 2.0 to 4.0)
