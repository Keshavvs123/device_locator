/**
 * Core Application Dashboard Logic: Real-Time Mobile Localization System
 */

// Global App State
let activeDeviceId = 'android_test_01';
let activePhoneNumber = '';
let pollingTimer = null;
let map = null;
let signalChart = null;
let accuracyChart = null;
let isDarkMode = true;

// Map Markers and Layers
let gpsMarker = null;
let gpsAccuracyCircle = null;
let estMarker = null;
let estAccuracyCircle = null;
let gpsPathLine = null;
let estPathLine = null;
let towerMarkersGroup = null;

// Tracked historical arrays for charts
let historyData = [];
let signalChartData = { labels: [], rssi: [], battery: [] };
let accuracyChartData = { labels: [], gpsAcc: [], estAcc: [] };

// Simulated Route coordinates in Banashankari, Bangalore, India for demonstration
const mockRoute = [
    { lat: 12.9250, lon: 77.5460, speed: 1.2, battery: 85 },
    { lat: 12.9259, lon: 77.5474, speed: 2.1, battery: 84 },
    { lat: 12.9270, lon: 77.5489, speed: 3.4, battery: 84 },
    { lat: 12.9283, lon: 77.5504, speed: 4.5, battery: 83 },
    { lat: 12.9296, lon: 77.5519, speed: 5.2, battery: 83 },
    { lat: 12.9309, lon: 77.5534, speed: 4.8, battery: 82 },
    { lat: 12.9324, lon: 77.5549, speed: 3.9, battery: 82 },
    { lat: 12.9339, lon: 77.5559, speed: 2.5, battery: 81 },
    { lat: 12.9354, lon: 77.5544, speed: 1.8, battery: 81 },
    { lat: 12.9369, lon: 77.5529, speed: 1.0, battery: 80 },
    { lat: 12.9359, lon: 77.5504, speed: 2.4, battery: 80 },
    { lat: 12.9344, lon: 77.5479, speed: 3.6, battery: 79 },
    { lat: 12.9329, lon: 77.5454, speed: 4.2, battery: 79 },
    { lat: 12.9314, lon: 77.5429, speed: 4.9, battery: 78 },
    { lat: 12.9294, lon: 77.5404, speed: 5.5, battery: 78 },
    { lat: 12.9274, lon: 77.5419, speed: 3.8, battery: 77 },
    { lat: 12.9259, lon: 77.5434, speed: 2.2, battery: 77 },
    { lat: 12.9250, lon: 77.5460, speed: 1.5, battery: 76 }
];

let mockSimulationInterval = null;
let mockStepIndex = 0;

// Initialize on DOM Load
document.addEventListener('DOMContentLoaded', () => {
    initMap();
    initCharts();
    setupEventHandlers();
    loadDeviceConfiguration();
    
    // Start live updates polling
    startPolling();
});

// ----------------- MAP SETUP -----------------
function initMap() {
    // Center initially on SF
    map = L.map('map', {
        zoomControl: true,
        attributionControl: true
    }).setView([12.9250, 77.5460], 14);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
    }).addTo(map);

    // Initial Path polylines
    gpsPathLine = L.polyline([], { color: '#3b82f6', weight: 4, opacity: 0.8 }).addTo(map);
    estPathLine = L.polyline([], { color: '#10b981', weight: 3, opacity: 0.6, dashArray: '5, 10' }).addTo(map);
    
    // Feature group for cell towers
    towerMarkersGroup = L.featureGroup().addTo(map);

    // Turn off auto-center if the user drags or zooms the map manually
    map.on('dragstart', () => {
        const toggle = document.getElementById('autocenter-toggle');
        if (toggle) toggle.checked = false;
    });
    map.on('zoomstart', () => {
        const toggle = document.getElementById('autocenter-toggle');
        if (toggle) toggle.checked = false;
    });

    // Load cell towers coordinates immediately from backend
    loadCellTowers();
}

function loadCellTowers() {
    fetch('/api/cellinfo')
        .then(res => res.json())
        .then(towers => {
            towerMarkersGroup.clearLayers();
            towers.forEach(t => {
                const towerIcon = L.divIcon({
                    className: 'custom-tower-marker',
                    html: `<div class="tower-beacon" style="background-color: #f59e0b;"><i class="bi bi-broadcast"></i></div>`,
                    iconSize: [24, 24],
                    iconAnchor: [12, 12]
                });
                
                const marker = L.marker([t.latitude, t.longitude], { icon: towerIcon });
                marker.bindPopup(`
                    <strong style="color:#0a0c10;">Cell Tower</strong><br>
                    Carrier: ${t.carrier}<br>
                    Cell ID: ${t.cell_id}<br>
                    LAC: ${t.lac}<br>
                    MCC/MNC: ${t.mcc}/${t.mnc}<br>
                    Coordinates: ${t.latitude.toFixed(5)}, ${t.longitude.toFixed(5)}
                `);
                towerMarkersGroup.addLayer(marker);
            });
        })
        .catch(err => console.error("Error loading cell towers:", err));
}

// ----------------- CHART SETUP -----------------
function initCharts() {
    const signalCtx = document.getElementById('signalChart').getContext('2d');
    const accuracyCtx = document.getElementById('accuracyChart').getContext('2d');

    // Chart Options Configuration
    const baseOptions = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: {
                labels: { color: isDarkMode ? '#f3f4f6' : '#1b2433' }
            }
        },
        scales: {
            x: {
                grid: { color: 'rgba(255,255,255,0.05)' },
                ticks: { color: '#9ca3af', font: { size: 9 } }
            },
            y: {
                grid: { color: 'rgba(255,255,255,0.05)' },
                ticks: { color: '#9ca3af' }
            }
        }
    };

    signalChart = new Chart(signalCtx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                {
                    label: 'RSSI (dBm)',
                    data: [],
                    borderColor: '#f59e0b',
                    backgroundColor: 'rgba(245, 158, 11, 0.1)',
                    yAxisID: 'y-rssi',
                    tension: 0.3
                },
                {
                    label: 'Battery (%)',
                    data: [],
                    borderColor: '#3b82f6',
                    backgroundColor: 'rgba(59, 130, 246, 0.05)',
                    yAxisID: 'y-battery',
                    tension: 0.3,
                    borderDash: [5, 5]
                }
            ]
        },
        options: {
            ...baseOptions,
            scales: {
                ...baseOptions.scales,
                'y-rssi': {
                    position: 'left',
                    min: -115,
                    max: -45,
                    title: { display: true, text: 'Signal (dBm)', color: '#f59e0b' },
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    ticks: { color: '#9ca3af' }
                },
                'y-battery': {
                    position: 'right',
                    min: 0,
                    max: 100,
                    title: { display: true, text: 'Battery (%)', color: '#3b82f6' },
                    grid: { drawOnChartArea: false },
                    ticks: { color: '#9ca3af' }
                }
            }
        }
    });

    accuracyChart = new Chart(accuracyCtx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                {
                    label: 'GPS Accuracy (m)',
                    data: [],
                    borderColor: '#3b82f6',
                    backgroundColor: 'rgba(59, 130, 246, 0.1)',
                    tension: 0.3
                },
                {
                    label: 'Est. Accuracy (m)',
                    data: [],
                    borderColor: '#10b981',
                    backgroundColor: 'rgba(16, 185, 129, 0.1)',
                    tension: 0.3
                }
            ]
        },
        options: baseOptions
    });
}

function updateCharts() {
    // Prepare arrays
    const labels = historyData.slice(-15).map(u => {
        const d = new Date(u.timestamp);
        return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    });
    
    const rssis = historyData.slice(-15).map(u => u.network ? u.network.rssi : null);
    const batteries = historyData.slice(-15).map(u => u.network ? u.network.battery : null);
    
    const gpsAccs = historyData.slice(-15).map(u => u.gps ? u.gps.accuracy : null);
    const estAccs = historyData.slice(-15).map(u => u.estimate ? u.estimate.accuracy : null);

    // Update signal quality charts
    signalChart.data.labels = labels;
    signalChart.data.datasets[0].data = rssis;
    signalChart.data.datasets[1].data = batteries;
    signalChart.update();

    // Update accuracy evaluation charts
    accuracyChart.data.labels = labels;
    accuracyChart.data.datasets[0].data = gpsAccs;
    accuracyChart.data.datasets[1].data = estAccs;
    accuracyChart.update();
}

// ----------------- CORE DATA SYNC & RENDERING -----------------
function startPolling() {
    if (pollingTimer) clearInterval(pollingTimer);
    fetchTelemetry();
    pollingTimer = setInterval(fetchTelemetry, 3000);
}

function fetchTelemetry() {
    const queryParam = activePhoneNumber 
        ? `phone_number=${encodeURIComponent(activePhoneNumber)}` 
        : `device_id=${encodeURIComponent(activeDeviceId)}`;

    // 1. Fetch latest telemetry point
    fetch(`/api/latest?${queryParam}`)
        .then(res => {
            if (!res.ok) throw new Error("No updates");
            return res.json();
        })
        .then(update => {
            document.getElementById('sync-badge').className = "badge bg-success";
            document.getElementById('sync-badge').textContent = update.is_online ? "CONNECTED" : "OFFLINE CACHED";
            
            updateTelemetryDisplay(update);
            renderCurrentPositions(update);
        })
        .catch(err => {
            document.getElementById('sync-badge').className = "badge bg-secondary";
            document.getElementById('sync-badge').textContent = "DISCONNECTED";
        });

    // 2. Fetch statistics
    fetch(`/api/statistics?${queryParam}`)
        .then(res => res.json())
        .then(stats => {
            updateStatsUI(stats);
        })
        .catch(err => console.error("Error statistics:", err));

    // 3. Fetch history list to populate polyline trail
    fetch(`/api/history?${queryParam}&limit=100`)
        .then(res => res.json())
        .then(data => {
            historyData = data;
            drawPathTrails();
            updateCharts();
            if (document.getElementById('section-heading').textContent.toLowerCase().includes('history')) {
                  renderHistoryTab();
            }
        })
        .catch(err => console.error("Error history:", err));
}

function updateTelemetryDisplay(u) {
    document.getElementById('tracked-device-name').textContent = u.phone_number 
        ? `${u.phone_number} (${u.device_id})` 
        : u.device_id;
    document.getElementById('active-update-time').textContent = new Date(u.timestamp).toLocaleTimeString();
    
    // Hide placeholder, show values table
    document.getElementById('telemetry-placeholder').classList.add('d-none');
    document.getElementById('telemetry-values').classList.remove('d-none');

    // Bind fields
    document.getElementById('tele-device-id').textContent = u.device_id;
    document.getElementById('tele-time').textContent = new Date(u.timestamp).toLocaleString();
    document.getElementById('tele-battery').textContent = u.network ? `${u.network.battery}%` : '-';
    document.getElementById('tele-sync').innerHTML = u.is_online 
        ? `<span class="text-success"><i class="bi bi-cloud-check-fill"></i> Live Cloud</span>`
        : `<span class="text-warning"><i class="bi bi-cloud-slash-fill"></i> Room Cache Synced</span>`;

    if (u.gps) {
        document.getElementById('kpi-gps').textContent = `${u.gps.lat.toFixed(5)}, ${u.gps.lon.toFixed(5)}`;
        document.getElementById('tele-gps-lat').textContent = u.gps.lat.toFixed(6);
        document.getElementById('tele-gps-lon').textContent = u.gps.lon.toFixed(6);
        document.getElementById('tele-gps-acc').textContent = `${u.gps.accuracy.toFixed(1)} m`;
        document.getElementById('tele-gps-speed').textContent = `${(u.gps.speed * 3.6).toFixed(1)} km/h (${u.gps.speed.toFixed(1)} m/s)`;
    } else {
        document.getElementById('kpi-gps').textContent = "Unavailable";
    }

    if (u.network) {
        document.getElementById('tele-net-type').textContent = u.network.type;
        document.getElementById('tele-net-mcc-mnc').textContent = `${u.network.mcc} / ${u.network.mnc}`;
        document.getElementById('tele-net-lac').textContent = u.network.lac;
        document.getElementById('tele-net-cid').textContent = u.network.cell_id;
        document.getElementById('tele-net-rssi').textContent = `${u.network.rssi} dBm`;
        
        let signalClass = 'text-success';
        if (u.network.rssi < -95) signalClass = 'text-danger';
        else if (u.network.rssi < -80) signalClass = 'text-warning';
        document.getElementById('kpi-battery-net').innerHTML = `${u.network.type} | <span class="${signalClass}">${u.network.rssi} dBm</span>`;
    }

    if (u.estimate) {
        document.getElementById('kpi-cellular-est').textContent = `${u.estimate.lat.toFixed(5)}, ${u.estimate.lon.toFixed(5)}`;
        document.getElementById('tele-est-lat').textContent = u.estimate.lat.toFixed(6);
        document.getElementById('tele-est-lon').textContent = u.estimate.lon.toFixed(6);
        document.getElementById('tele-est-acc').textContent = `± ${u.estimate.accuracy.toFixed(1)} m`;
        
        // Count visible towers
        let towersCount = u.network && u.network.cell_id ? 1 : 0;
        towersCount += u.neighbors ? u.neighbors.length : 0;
        document.getElementById('tele-est-towers').textContent = `${towersCount} towers in update`;
    } else {
        document.getElementById('kpi-cellular-est').textContent = "Awaiting 3+ Towers";
        document.getElementById('tele-est-lat').textContent = "Not Computed";
        document.getElementById('tele-est-lon').textContent = "Not Computed";
        document.getElementById('tele-est-acc').textContent = "-";
        document.getElementById('tele-est-towers').textContent = "0";
    }
}

function updateStatsUI(s) {
    document.getElementById('kpi-speed-dist').textContent = `${s.avg_speed_kmh.toFixed(1)} km/h | ${s.distance_km.toFixed(2)} km`;
}

function renderCurrentPositions(u) {
    const showGPS = document.getElementById('gps-toggle').checked;
    const showEst = document.getElementById('cell-est-toggle').checked;

    // GPS Position Marker
    if (u.gps && showGPS) {
        const gpsLatLng = [u.gps.lat, u.gps.lon];
        
        if (!gpsMarker) {
            const bluePulseIcon = L.divIcon({
                className: 'gps-pulse-marker',
                html: `<div class="marker-pulse-outer"><div class="marker-pulse-inner"></div></div>`,
                iconSize: [20, 20],
                iconAnchor: [10, 10]
            });
            gpsMarker = L.marker(gpsLatLng, { icon: bluePulseIcon }).addTo(map);
            gpsMarker.bindPopup("<strong>Device True Position (GPS)</strong>");
        } else {
            gpsMarker.setLatLng(gpsLatLng);
        }

        if (!gpsAccuracyCircle) {
            gpsAccuracyCircle = L.circle(gpsLatLng, {
                radius: u.gps.accuracy,
                color: '#3b82f6',
                fillColor: '#3b82f6',
                fillOpacity: 0.1,
                weight: 1
            }).addTo(map);
        } else {
            gpsAccuracyCircle.setLatLng(gpsLatLng);
            gpsAccuracyCircle.setRadius(u.gps.accuracy);
        }
    } else {
        if (gpsMarker) { map.removeLayer(gpsMarker); gpsMarker = null; }
        if (gpsAccuracyCircle) { map.removeLayer(gpsAccuracyCircle); gpsAccuracyCircle = null; }
    }

    // Cellular Trilateration Position Marker
    if (u.estimate && showEst) {
        const estLatLng = [u.estimate.lat, u.estimate.lon];

        if (!estMarker) {
            const greenPulseIcon = L.divIcon({
                className: 'est-pulse-marker',
                html: `<div class="marker-pulse-outer-green"><div class="marker-pulse-inner-green"></div></div>`,
                iconSize: [20, 20],
                iconAnchor: [10, 10]
            });
            estMarker = L.marker(estLatLng, { icon: greenPulseIcon }).addTo(map);
            estMarker.bindPopup(`
                <strong>Estimated Position (Trilateration)</strong><br>
                Confidence Radius: ±${u.estimate.accuracy.toFixed(1)}m
            `);
        } else {
            estMarker.setLatLng(estLatLng);
            estMarker.getPopup().setContent(`
                <strong>Estimated Position (Trilateration)</strong><br>
                Confidence Radius: ±${u.estimate.accuracy.toFixed(1)}m
            `);
        }

        if (!estAccuracyCircle) {
            estAccuracyCircle = L.circle(estLatLng, {
                radius: u.estimate.accuracy,
                color: '#10b981',
                fillColor: '#10b981',
                fillOpacity: 0.15,
                weight: 1,
                dashArray: '4, 4'
            }).addTo(map);
        } else {
            estAccuracyCircle.setLatLng(estLatLng);
            estAccuracyCircle.setRadius(u.estimate.accuracy);
        }
    } else {
        if (estMarker) { map.removeLayer(estMarker); estMarker = null; }
        if (estAccuracyCircle) { map.removeLayer(estAccuracyCircle); estAccuracyCircle = null; }
    }

    // Pan map to latest position if auto-center is checked
    const showAutocenter = document.getElementById('autocenter-toggle').checked;
    if (showAutocenter) {
        if (u.gps && showGPS) {
            map.setView([u.gps.lat, u.gps.lon]);
        } else if (u.estimate && showEst) {
            map.setView([u.estimate.lat, u.estimate.lon]);
        }
    }
}

function drawPathTrails() {
    const showGPS = document.getElementById('gps-toggle').checked;
    const showEst = document.getElementById('cell-est-toggle').checked;

    if (showGPS) {
        const gpsCoords = historyData.filter(u => u.gps).map(u => [u.gps.lat, u.gps.lon]);
        gpsPathLine.setLatLngs(gpsCoords);
    } else {
        gpsPathLine.setLatLngs([]);
    }

    if (showEst) {
        const estCoords = historyData.filter(u => u.estimate).map(u => [u.estimate.lat, u.estimate.lon]);
        estPathLine.setLatLngs(estCoords);
    } else {
        estPathLine.setLatLngs([]);
    }
}

// ----------------- SIDEBAR SECTIONS ROUTING -----------------
function setupEventHandlers() {
    // Menu routing clicks
    document.getElementById('menu-dashboard').addEventListener('click', (e) => {
        e.preventDefault();
        setActiveTab('menu-dashboard', 'Live Telemetry');
        renderDashboardTab();
    });

    document.getElementById('menu-history').addEventListener('click', (e) => {
        e.preventDefault();
        setActiveTab('menu-history', 'Tracking History Log');
        renderHistoryTab();
    });

    document.getElementById('menu-analytics').addEventListener('click', (e) => {
        e.preventDefault();
        setActiveTab('menu-analytics', 'Core Analytics Dashboard');
        renderAnalyticsTab();
    });

    document.getElementById('menu-towers').addEventListener('click', (e) => {
        e.preventDefault();
        setActiveTab('menu-towers', 'Cellular Towers Inventory');
        renderTowersTab();
    });

    // Dark mode toggle
    document.getElementById('dark-mode-toggle').addEventListener('click', () => {
        isDarkMode = !isDarkMode;
        document.body.classList.toggle('light-theme', !isDarkMode);
        document.body.classList.toggle('dark-theme', isDarkMode);
        
        const themeIcon = document.getElementById('theme-icon');
        if (isDarkMode) {
            themeIcon.className = "bi bi-sun-fill";
            themeIcon.style.color = "";
        } else {
            themeIcon.className = "bi bi-moon-fill";
            themeIcon.style.color = "#1b2433";
        }
        
        // Re-draw map tile layer/adjustments if needed
        loadCellTowers();
        
        // Re-draw charts with updated font colors
        initCharts();
        updateCharts();
    });

    // Device registration modal handlers
    document.getElementById('btn-register-device').addEventListener('click', () => {
        const modal = new bootstrap.Modal(document.getElementById('registerModal'));
        document.getElementById('device-id-input').value = activeDeviceId;
        
        let rawPhone = activePhoneNumber;
        let selectedCode = "+91"; // default
        
        const codes = ["+91", "+1", "+44", "+61", "+971", "+81", "+49", "+33", "+65"];
        for (let code of codes) {
            if (rawPhone.startsWith(code)) {
                selectedCode = code;
                rawPhone = rawPhone.substring(code.length);
                break;
            }
        }
        
        document.getElementById('country-code-select').value = selectedCode;
        document.getElementById('phone-number-input').value = rawPhone;
        
        // Reset GPS button style
        const gpsBtn = document.getElementById('btn-use-browser-gps');
        gpsBtn.innerHTML = `<i class="bi bi-crosshair"></i> Use Browser's Real GPS Location`;
        gpsBtn.className = "btn btn-outline-info btn-sm";
        gpsBtn.disabled = false;
        window.browserGPSCoords = null;
        
        modal.show();
    });

    document.getElementById('btn-use-browser-gps').addEventListener('click', () => {
        if (!navigator.geolocation) {
            alert("Geolocation is not supported by your browser.");
            return;
        }

        const btn = document.getElementById('btn-use-browser-gps');
        btn.innerHTML = `<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Fetching GPS...`;
        btn.disabled = true;

        navigator.geolocation.getCurrentPosition(
            (position) => {
                btn.innerHTML = `<i class="bi bi-check-circle-fill"></i> Location Captured`;
                btn.className = "btn btn-outline-success btn-sm";
                btn.disabled = false;
                
                window.browserGPSCoords = {
                    lat: position.coords.latitude,
                    lon: position.coords.longitude,
                    accuracy: position.coords.accuracy || 10
                };
            },
            (error) => {
                btn.innerHTML = `<i class="bi bi-exclamation-triangle-fill"></i> Failed to get GPS`;
                btn.className = "btn btn-outline-danger btn-sm";
                btn.disabled = false;
                alert("Error getting location: " + error.message);
            },
            { enableHighAccuracy: true, timeout: 5000, maximumAge: 0 }
        );
    });

    document.getElementById('btn-save-device-id').addEventListener('click', () => {
        const deviceIdInput = document.getElementById('device-id-input').value.trim();
        const countryCode = document.getElementById('country-code-select').value;
        const phoneInput = document.getElementById('phone-number-input').value.trim();
        
        let combinedPhone = "";
        if (phoneInput) {
            if (phoneInput.startsWith('+')) {
                combinedPhone = phoneInput;
            } else {
                combinedPhone = countryCode + phoneInput;
            }
        }
        
        if (deviceIdInput || combinedPhone) {
            activeDeviceId = deviceIdInput || 'android_test_01';
            activePhoneNumber = combinedPhone;
            
            localStorage.setItem('tracked_device_id', activeDeviceId);
            localStorage.setItem('tracked_phone_number', activePhoneNumber);
            
            // If browser GPS is captured, send a location update to the server immediately!
            if (window.browserGPSCoords) {
                const payload = {
                    device_id: activeDeviceId,
                    device_name: "Browser GPS Client",
                    phone_number: activePhoneNumber,
                    timestamp: Date.now(),
                    gps: {
                        lat: window.browserGPSCoords.lat,
                        lon: window.browserGPSCoords.lon,
                        accuracy: window.browserGPSCoords.accuracy,
                        speed: 0
                    },
                    network: {
                        type: "WiFi Geolocation",
                        battery: 100,
                        cell_id: 1001,
                        lac: 100,
                        mcc: 404,
                        mnc: 45,
                        rssi: -55
                    },
                    neighbors: [],
                    is_online: true
                };
                
                fetch('/api/location', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                })
                .then(res => res.json())
                .then(resData => {
                    console.log("Registered current browser location successfully");
                    fetchTelemetry();
                })
                .catch(err => console.error("Failed to post browser location:", err));
            }
            
            bootstrap.Modal.getInstance(document.getElementById('registerModal')).hide();
            
            // Clear current map markers and history
            if (gpsMarker) { map.removeLayer(gpsMarker); gpsMarker = null; }
            if (gpsAccuracyCircle) { map.removeLayer(gpsAccuracyCircle); gpsAccuracyCircle = null; }
            if (estMarker) { map.removeLayer(estMarker); estMarker = null; }
            if (estAccuracyCircle) { map.removeLayer(estAccuracyCircle); estAccuracyCircle = null; }
            gpsPathLine.setLatLngs([]);
            estPathLine.setLatLngs([]);
            
            // Restart polling
            startPolling();
        }
    });

    // Export to CSV
    document.getElementById('btn-export-csv').addEventListener('click', exportToCSV);

    // Map layer visibility toggles
    document.getElementById('gps-toggle').addEventListener('change', () => {
        fetchTelemetry();
    });
    document.getElementById('cell-est-toggle').addEventListener('change', () => {
        fetchTelemetry();
    });
    document.getElementById('towers-toggle').addEventListener('change', () => {
        if (document.getElementById('towers-toggle').checked) {
            map.addLayer(towerMarkersGroup);
        } else {
            map.removeLayer(towerMarkersGroup);
        }
    });

    // Demo Simulation trigger
    document.getElementById('btn-trigger-simulation').addEventListener('click', triggerMockSimulation);
}

function setActiveTab(menuId, headingText) {
    document.querySelectorAll('.sidebar-menu .nav-link').forEach(link => {
        link.classList.remove('active');
    });
    document.getElementById(menuId).classList.add('active');
    document.getElementById('section-heading').textContent = headingText;
}

function loadDeviceConfiguration() {
    const savedId = localStorage.getItem('tracked_device_id');
    if (savedId) {
        activeDeviceId = savedId;
    }
    activePhoneNumber = localStorage.getItem('tracked_phone_number') || '';
}

// ----------------- CSV EXPORT -----------------
function exportToCSV() {
    if (historyData.length === 0) {
        alert("No tracking data available to export.");
        return;
    }

    let csvContent = "data:text/csv;charset=utf-8,";
    csvContent += "ID,Timestamp,GPS Latitude,GPS Longitude,GPS Accuracy(m),GPS Speed(m/s),Battery(%),Network,Cell ID,LAC,RSSI(dBm),Est Latitude,Est Longitude,Est Accuracy(m),Is Online\n";

    historyData.forEach(u => {
        const row = [
            u.id,
            new Date(u.timestamp).toISOString(),
            u.gps ? u.gps.lat : "",
            u.gps ? u.gps.lon : "",
            u.gps ? u.gps.accuracy : "",
            u.gps ? u.gps.speed : "",
            u.network ? u.network.battery : "",
            u.network ? u.network.type : "",
            u.network ? u.network.cell_id : "",
            u.network ? u.network.lac : "",
            u.network ? u.network.rssi : "",
            u.estimate ? u.estimate.lat : "",
            u.estimate ? u.estimate.lon : "",
            u.estimate ? u.estimate.accuracy : "",
            u.is_online ? "1" : "0"
        ].join(",");
        csvContent += row + "\n";
    });

    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", `telelocate_history_${activeDeviceId}_${Date.now()}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

// ----------------- TAB RENDERING LOGIC -----------------
function renderDashboardTab() {
    // Restore default layout (Map + charts grid)
    const content = document.getElementById('content-secondary-section');
    content.innerHTML = `
        <div class="col-md-6">
            <div class="card glass-card shadow-sm">
                <div class="card-header bg-transparent border-bottom-0 pb-0">
                    <h5 class="card-title">Signal Quality & Battery Trend</h5>
                </div>
                <div class="card-body">
                    <div class="chart-container" style="position: relative; height:250px;">
                        <canvas id="signalChart"></canvas>
                    </div>
                </div>
            </div>
        </div>
        <div class="col-md-6">
            <div class="card glass-card shadow-sm">
                <div class="card-header bg-transparent border-bottom-0 pb-0">
                    <h5 class="card-title">Localization Error vs GPS Accuracy</h5>
                </div>
                <div class="card-body">
                    <div class="chart-container" style="position: relative; height:250px;">
                        <canvas id="accuracyChart"></canvas>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // Reinitialize chart DOM elements
    initCharts();
    updateCharts();
}

function renderHistoryTab() {
    const container = document.getElementById('content-secondary-section');
    
    let listHTML = `
        <div class="col-12">
            <div class="card glass-card shadow-sm">
                <div class="card-header bg-transparent border-bottom-0 pb-0 d-flex justify-content-between align-items-center">
                    <h5 class="card-title mb-0">Chronological Location Updates</h5>
                    <span class="badge bg-primary">${historyData.length} records</span>
                </div>
                <div class="card-body">
                    <div class="history-list-group px-1">
    `;

    if (historyData.length === 0) {
        listHTML += `<p class="text-center py-4 text-muted">No historical localization logs found.</p>`;
    } else {
        // Reverse array to display latest at the top
        [...historyData].reverse().forEach(u => {
            const dateStr = new Date(u.timestamp).toLocaleString();
            const gpsCoords = u.gps ? `${u.gps.lat.toFixed(5)}, ${u.gps.lon.toFixed(5)} (±${u.gps.accuracy.toFixed(1)}m)` : 'N/A';
            const estCoords = u.estimate ? `${u.estimate.lat.toFixed(5)}, ${u.estimate.lon.toFixed(5)} (±${u.estimate.accuracy.toFixed(1)}m)` : 'Computing...';
            const rssi = u.network ? `${u.network.rssi} dBm (${u.network.type})` : 'N/A';

            listHTML += `
                <div class="history-item">
                    <div class="history-item-header mb-1">
                        <span><i class="bi bi-cpu text-info"></i> UPDATE ID: ${u.id}</span>
                        <span><i class="bi bi-clock"></i> ${dateStr}</span>
                    </div>
                    <div class="row text-light small">
                        <div class="col-md-4"><strong>GPS Pos:</strong> ${gpsCoords}</div>
                        <div class="col-md-4"><strong>Est Cell Pos:</strong> ${estCoords}</div>
                        <div class="col-md-4"><strong>Cell Identity:</strong> ID: ${u.network?.cell_id || 'N/A'}, RSSI: ${rssi}</div>
                    </div>
                </div>
            `;
        });
    }

    listHTML += `
                    </div>
                </div>
            </div>
        </div>
    `;
    
    container.innerHTML = listHTML;
}

function renderAnalyticsTab() {
    const container = document.getElementById('content-secondary-section');
    
    fetch(`/api/statistics?device_id=${activeDeviceId}`)
        .then(res => res.json())
        .then(stats => {
            container.innerHTML = `
                <div class="col-md-4">
                    <div class="card glass-card text-center p-4 h-100 shadow-sm">
                        <div class="display-5 text-primary mb-2"><i class="bi bi-compass"></i></div>
                        <h6 class="card-subtitle text-muted uppercase tracking-wider mb-2">Distance Travelled</h6>
                        <h2 class="card-title display-6 font-monospace">${stats.distance_km.toFixed(2)} km</h2>
                        <p class="text-secondary small mt-2">Cumulative distance calculated from GPS coordinate changes using the Haversine model.</p>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="card glass-card text-center p-4 h-100 shadow-sm">
                        <div class="display-5 text-warning mb-2"><i class="bi bi-speedometer2"></i></div>
                        <h6 class="card-subtitle text-muted uppercase tracking-wider mb-2">Average & Max Speed</h6>
                        <h2 class="card-title display-6 font-monospace">${stats.avg_speed_kmh.toFixed(1)} <span class="fs-6">km/h</span></h2>
                        <p class="text-secondary small mt-2">Peak Speed: <strong>${stats.max_speed_kmh.toFixed(1)} km/h</strong>.<br>Converted from Android GPS sensor telemetry data.</p>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="card glass-card text-center p-4 h-100 shadow-sm">
                        <div class="display-5 text-success mb-2"><i class="bi bi-broadcast"></i></div>
                        <h6 class="card-subtitle text-muted uppercase tracking-wider mb-2">Signal & Frequency</h6>
                        <h2 class="card-title display-6 font-monospace">${stats.avg_rssi} <span class="fs-6">dBm</span></h2>
                        <p class="text-secondary small mt-2">Average visible towers: <strong>${stats.avg_visible_towers}</strong>. Update rate: <strong>${stats.update_frequency_sec} sec</strong>.</p>
                    </div>
                </div>
            `;
        })
        .catch(err => {
            container.innerHTML = `<div class="col-12 text-center text-danger py-4">Failed to load statistics: Device data unavailable.</div>`;
        });
}

function renderTowersTab() {
    const container = document.getElementById('content-secondary-section');
    
    fetch('/api/cellinfo')
        .then(res => res.json())
        .then(towers => {
            let tableRows = '';
            towers.forEach(t => {
                tableRows += `
                    <tr>
                        <td>${t.cell_id}</td>
                        <td>${t.lac}</td>
                        <td>${t.mcc} / ${t.mnc}</td>
                        <td>${t.latitude.toFixed(5)}, ${t.longitude.toFixed(5)}</td>
                        <td>${t.carrier}</td>
                        <td><span class="badge bg-secondary">SIMULATED</span></td>
                    </tr>
                `;
            });

            container.innerHTML = `
                <div class="col-12">
                    <div class="card glass-card shadow-sm">
                        <div class="card-header bg-transparent border-bottom-0 pb-0">
                            <h5 class="card-title">Registered Cell Towers Database</h5>
                        </div>
                        <div class="card-body">
                            <div class="table-responsive">
                                <table class="table table-dark table-striped align-middle small">
                                    <thead>
                                        <tr>
                                            <th>Cell ID</th>
                                            <th>LAC/TAC</th>
                                            <th>MCC/MNC</th>
                                            <th>Location Coordinates</th>
                                            <th>Network Carrier</th>
                                            <th>Type</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        ${tableRows}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    </div>
                </div>
            `;
        })
        .catch(err => {
            container.innerHTML = `<div class="col-12 text-center text-danger py-4">Failed to load towers.</div>`;
        });
}

// ----------------- SIMULATED TELEMETRY STREAMER -----------------
function triggerMockSimulation() {
    const btn = document.getElementById('btn-trigger-simulation');
    
    if (mockSimulationInterval) {
        // Stop current simulation
        clearInterval(mockSimulationInterval);
        mockSimulationInterval = null;
        btn.innerHTML = `<i class="bi bi-play-circle-fill"></i> Run Mock Route Simulation`;
        btn.className = "btn btn-sm btn-warning w-100";
        return;
    }

    mockStepIndex = 0;
    btn.innerHTML = `<i class="bi bi-stop-circle-fill"></i> Stop Simulation Running`;
    btn.className = "btn btn-sm btn-danger w-100";
    
    // Fetch cell towers coordinates first to construct simulated RSSI values dynamically
    fetch('/api/cellinfo')
        .then(res => res.json())
        .then(seededTowers => {
            // Function to calculate Haversine distance in meters
            const distanceInMeters = (lat1, lon1, lat2, lon2) => {
                const R = 6371e3; // metres
                const phi1 = lat1 * Math.PI/180;
                const phi2 = lat2 * Math.PI/180;
                const deltaPhi = (lat2-lat1) * Math.PI/180;
                const deltaLambda = (lon2-lon1) * Math.PI/180;

                const a = Math.sin(deltaPhi/2) * Math.sin(deltaPhi/2) +
                        Math.cos(phi1) * Math.cos(phi2) *
                        Math.sin(deltaLambda/2) * Math.sin(deltaLambda/2);
                const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));

                return R * c;
            };

            // Stream update function
            const streamStep = () => {
                if (mockStepIndex >= mockRoute.length) {
                    clearInterval(mockSimulationInterval);
                    mockSimulationInterval = null;
                    btn.innerHTML = `<i class="bi bi-play-circle-fill"></i> Run Mock Route Simulation`;
                    btn.className = "btn btn-sm btn-warning w-100";
                    alert("Mock Route simulation completed successfully!");
                    return;
                }

                let currentPoint = mockRoute[mockStepIndex];
                if (window.browserGPSCoords) {
                    const latOffset = currentPoint.lat - 12.9250;
                    const lonOffset = currentPoint.lon - 77.5460;
                    currentPoint = {
                        lat: window.browserGPSCoords.lat + latOffset,
                        lon: window.browserGPSCoords.lon + lonOffset,
                        speed: currentPoint.speed,
                        battery: currentPoint.battery
                    };
                }
                
                // Calculate simulated RSSI for each tower based on mock GPS coordinate distance
                const towersWithSignals = seededTowers.map(t => {
                    const dist = distanceInMeters(currentPoint.lat, currentPoint.lon, t.latitude, t.longitude);
                    // Log-distance path loss: RSSI = A - 10 * eta * log10(dist)
                    // Let A = -45, eta = 3.0
                    let rssi = -45 - 10 * 3.0 * Math.log10(dist);
                    // Add small Gaussian random fluctuations
                    rssi += (Math.random() - 0.5) * 6;
                    rssi = Math.round(rssi);
                    // Clamp RSSI to typical mobile receiver limits (-113 dBm to -50 dBm)
                    rssi = Math.max(-113, Math.min(-50, rssi));

                    return { ...t, rssi, dist };
                });

                // Sort towers by proximity (closest tower is main registered serving tower)
                towersWithSignals.sort((a, b) => b.rssi - a.rssi); // Higher RSSI is closer

                // Select serving tower and up to 3 neighbors
                const mainTower = towersWithSignals[0];
                const neighbors = towersWithSignals.slice(1, 4).map(t => ({
                    cell_id: t.cell_id,
                    lac: t.lac,
                    rssi: t.rssi
                }));

                const payload = {
                    device_id: activeDeviceId,
                    device_name: "Demo Simulated Device",
                    phone_number: activePhoneNumber,
                    timestamp: Date.now(),
                    gps: {
                        lat: currentPoint.lat,
                        lon: currentPoint.lon,
                        accuracy: 3.5 + Math.random() * 2, // 3.5m to 5.5m accuracy
                        speed: currentPoint.speed
                    },
                    network: {
                        type: "4G LTE",
                        battery: currentPoint.battery,
                        cell_id: mainTower.cell_id,
                        lac: mainTower.lac,
                        mcc: mainTower.mcc,
                        mnc: mainTower.mnc,
                        rssi: mainTower.rssi
                    },
                    neighbors: neighbors,
                    is_online: true
                };

                // POST to local API
                fetch('/api/location', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                })
                .then(res => res.json())
                .then(resData => {
                    console.log(`Simulation Sync Step ${mockStepIndex + 1}/${mockRoute.length}: Success`);
                    // Fetch latest immediately to refresh maps/stats
                    fetchTelemetry();
                })
                .catch(err => console.error("Simulation Sync step failed:", err));

                mockStepIndex++;
            };

            // Run first step instantly, then schedule sequential intervals
            streamStep();
            mockSimulationInterval = setInterval(streamStep, 2500); // Step every 2.5 seconds
        })
        .catch(err => {
            console.error("Simulation failed to initialize cell towers mapping:", err);
            clearInterval(mockSimulationInterval);
            mockSimulationInterval = null;
            btn.innerHTML = `<i class="bi bi-play-circle-fill"></i> Run Mock Route Simulation`;
            btn.className = "btn btn-sm btn-warning w-100";
        });
}
