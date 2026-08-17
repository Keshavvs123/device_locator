# User Manual and Installation Guide
## Hybrid GPS + Cellular + Bluetooth Device Locator Hub

This guide provides steps to install, configure, compile, and run the FastAPI Backend, React Web Dashboard, and Kotlin Android Client Application.

---

### 1. Backend Server Installation

#### 1.1 Prerequisites
Ensure you have **Python 3.10** or newer installed. You can check your version using:
```bash
python --version
```

#### 1.2 Installation Steps
1. Navigate to the `backend/` directory:
   ```bash
   cd backend
   ```
2. Activate your virtual environment and install the required dependencies using `pip`:
   ```bash
   ..\.venv\Scripts\pip install -r requirements.txt
   ```

#### 1.3 Running the FastAPI Server
1. Set your database connection environment variable (falls back to local SQLite if left empty):
   ```powershell
   $env:DATABASE_URL="sqlite:///./device_locator.db"
   ```
2. Start the Uvicorn development server:
   ```powershell
   ..\.venv\Scripts\uvicorn app.main:app --reload --host 0.0.0.0 --port 5000
   ```
3. The server starts at `http://localhost:5000`. It automatically creates database tables and seeds simulated carrier cell towers (Jio and Airtel) in the Banashankari, Bangalore area.

---

### 2. React Web Dashboard Installation

#### 2.1 Prerequisites
Ensure you have **Node.js** (v18+) and npm installed.

#### 2.2 Installation Steps
1. Navigate to the `web-dashboard/` directory:
   ```bash
   cd web-dashboard
   ```
2. Install npm packages:
   ```bash
   npm install
   ```
3. Run the development server:
   ```bash
   npm run dev
   ```
4. Access the web interface in your browser at `http://localhost:3000`.

---

### 3. Android Client Compilation

#### 3.1 Prerequisites
* Install **Android Studio** (Koala or newer).
* Android SDK Platform 34 and Build Tools installed.
* An Android device with developer options enabled or an Android Emulator.

#### 3.2 Compilation Steps
1. Open Android Studio.
2. Select **File > Open** and select the `android-app/` directory.
3. Configure your Google Maps API Key in `AndroidManifest.xml` under:
   ```xml
   <meta-data
       android:name="com.google.android.geo.API_KEY"
       android:value="YOUR_GOOGLE_MAPS_API_KEY" />
   ```
4. Allow Gradle to synchronize dependencies.
5. Connect your device (with USB debugging enabled) or start an emulator.
6. Click **Run > Run 'app'** to compile and launch the application.

---

### 4. Running a System Demonstration

#### 4.1 Step 1: User Registration and Login
1. Open the Web Dashboard at `http://localhost:3000`.
2. Tap **Sign Up** to register a new account (e.g. `commander@telelocate.in`).
3. Sign in to obtain your secure JWT session access token.

#### 4.2 Step 2: Device Registration
1. In the Web Dashboard sidebar, register your Android device by entering a unique Device ID (e.g. `pixel_node_01`) and Device Name.
2. The device is now securely mapped to your user profile.

#### 4.3 Step 3: Start Telemetry Streaming on Android
1. Open the **Device Locator** application on your Android phone.
2. Enter the server configuration:
   - **Server URL**: Enter your host IP (e.g., `http://192.168.1.37:5000/`).
   - **Device ID**: Enter `pixel_node_01`.
3. Tap **Start Service**.
4. The foreground service starts tracking. If GPS is available, it streams fine locations; otherwise, it scans cellular carrier tower telemetry and sends cell metrics to calculate triangulation estimates on the server!

#### 4.4 Step 4: Live Map Tracking
1. Open your browser dashboard.
2. Select `pixel_node_01` from your devices list.
3. Watch the map viewport auto-center and plot coordinates instantly:
   - **Blue Dot**: High-accuracy GPS location fix.
   - **Green Dot**: Calculated cell-tower fallback estimate (trilateration/centroid).
   - **Dashed Trails**: Historical trace route line overlay.
