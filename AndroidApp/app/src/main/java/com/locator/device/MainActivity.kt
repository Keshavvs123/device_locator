package com.locator.device

import android.Manifest
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import android.graphics.Color
import android.location.Location
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.util.Log
import android.widget.ArrayAdapter
import android.widget.Toast

import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat

import com.google.android.gms.location.FusedLocationProviderClient
import com.google.android.gms.location.LocationCallback
import com.google.android.gms.location.LocationRequest
import com.google.android.gms.location.LocationResult
import com.google.android.gms.location.LocationServices
import com.google.android.gms.location.Priority

import com.google.android.gms.maps.CameraUpdateFactory
import com.google.android.gms.maps.GoogleMap
import com.google.android.gms.maps.OnMapReadyCallback
import com.google.android.gms.maps.SupportMapFragment

import com.google.android.gms.maps.model.BitmapDescriptorFactory
import com.google.android.gms.maps.model.Circle
import com.google.android.gms.maps.model.CircleOptions
import com.google.android.gms.maps.model.LatLng
import com.google.android.gms.maps.model.Marker
import com.google.android.gms.maps.model.MarkerOptions

import com.google.gson.Gson
import com.google.gson.reflect.TypeToken

import com.locator.device.api.ApiClient
import com.locator.device.api.model.RecoveryLocationResponse
import com.locator.device.api.model.RecoveryRequest
import com.locator.device.database.AppDatabase
import com.locator.device.databinding.ActivityMainBinding
import com.locator.device.service.LocationService

import retrofit2.Call
import retrofit2.Callback
import retrofit2.Response

import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.concurrent.Executors


class MainActivity : AppCompatActivity(), OnMapReadyCallback {

    private lateinit var binding: ActivityMainBinding

    // ============================================================
    // GOOGLE MAP
    // ============================================================

    private var googleMap: GoogleMap? = null

    // Own phone GPS
    private var gpsMarker: Marker? = null
    private var gpsCircle: Circle? = null

    // Cell tower estimate
    private var estMarker: Marker? = null
    private var estCircle: Circle? = null

    // Recovered/lost device
    private var recoveryMarker: Marker? = null
    private var recoveryCircle: Circle? = null


    // ============================================================
    // GPS
    // ============================================================

    private lateinit var fusedLocationClient:
            FusedLocationProviderClient

    private lateinit var locationRequest:
            LocationRequest

    private lateinit var locationCallback:
            LocationCallback

    private var gpsUpdatesRunning = false


    // ============================================================
    // TRACKING
    // ============================================================

    private var isTrackingRunning = false


    // ============================================================
    // THREADS
    // ============================================================

    private val dbExecutor =
        Executors.newSingleThreadExecutor()

    private val mainHandler =
        Handler(Looper.getMainLooper())

    private val gson =
        Gson()


    // ============================================================
    // RECEIVERS
    // ============================================================

    private var locationReceiver:
            BroadcastReceiver? = null

    private var capacityReceiver:
            BroadcastReceiver? = null


    companion object {

        private const val PERMISSION_REQUEST_CODE = 123

        private const val GPS_UPDATE_INTERVAL = 3000L

        private const val GPS_FASTEST_INTERVAL = 1500L

        private const val TAG = "MainActivity"
    }


    // ============================================================
    // ON CREATE
    // ============================================================

    override fun onCreate(
        savedInstanceState: Bundle?
    ) {

        super.onCreate(savedInstanceState)

        binding =
            ActivityMainBinding.inflate(
                layoutInflater
            )

        setContentView(binding.root)


        // ========================================================
        // LOCATION CLIENT
        // ========================================================

        fusedLocationClient =
            LocationServices
                .getFusedLocationProviderClient(
                    this
                )


        // ========================================================
        // COUNTRY CODE
        // ========================================================

        val countryCodes = arrayOf(
            "+91 (IN)",
            "+1 (US)",
            "+44 (UK)",
            "+61 (AU)",
            "+971 (AE)",
            "+81 (JP)",
            "+49 (DE)",
            "+33 (FR)",
            "+65 (SG)"
        )


        val spinnerAdapter =
            ArrayAdapter(
                this,
                android.R.layout.simple_spinner_item,
                countryCodes
            )


        spinnerAdapter.setDropDownViewResource(
            android.R.layout.simple_spinner_dropdown_item
        )


        binding.spinnerCountryCode.adapter =
            spinnerAdapter


        // ========================================================
        // LOAD CONFIG
        // ========================================================

        loadPreferences()


        // ========================================================
        // MAP
        // ========================================================

        val mapFragment =
            supportFragmentManager
                .findFragmentById(
                    R.id.map
                ) as SupportMapFragment?


        mapFragment?.getMapAsync(this)


        // ========================================================
        // START TRACKING
        // ========================================================

        binding.btnStartTracking.setOnClickListener {

            if (checkAndRequestPermissions()) {

                startTrackingService()

                startGpsUpdates()
            }
        }


        // ========================================================
        // STOP TRACKING
        // ========================================================

        binding.btnStopTracking.setOnClickListener {

            stopTrackingService()

            stopGpsUpdates()
        }


        // ========================================================
        // RECOVERY
        // ========================================================

        setupRecovery()


        // ========================================================
        // RECEIVERS
        // ========================================================

        setupReceivers()


        // ========================================================
        // CACHE
        // ========================================================

        startCacheCountMonitor()
    }


   // ============================================================
// RECOVERY SETUP
// ============================================================

private fun setupRecovery() {

    binding.btnFindDevice.setOnClickListener {

        val phoneNumber =
            binding.editRecoveryPhone
                .text
                .toString()
                .trim()

        val recoveryCode =
            binding.editRecoveryCode
                .text
                .toString()
                .trim()


        // ========================================================
        // VALIDATE PHONE NUMBER
        // ========================================================

        if (phoneNumber.isEmpty()) {

            binding.txtRecoveryStatus.text =
                "Please enter the phone number."

            binding.editRecoveryPhone.requestFocus()

            return@setOnClickListener
        }


        // ========================================================
        // VALIDATE RECOVERY CODE
        // ========================================================

        if (recoveryCode.isEmpty()) {

            binding.txtRecoveryStatus.text =
                "Please enter the recovery code."

            binding.editRecoveryCode.requestFocus()

            return@setOnClickListener
        }


        // ========================================================
        // FIND DEVICE
        // ========================================================

        findDeviceByRecoveryCode(
            phoneNumber,
            recoveryCode
        )
    }
}



    // ============================================================
// FIND DEVICE USING PHONE NUMBER + RECOVERY CODE
// ============================================================

private fun findDeviceByRecoveryCode(
    phoneNumber: String,
    recoveryCode: String
) {

    // ========================================================
    // GET SERVER URL
    // ========================================================

    val serverUrl =
        binding.editServerUrl
            .text
            .toString()
            .trim()


    if (
        serverUrl.isEmpty() ||
        serverUrl == "http://" ||
        serverUrl == "https://"
    ) {

        binding.txtRecoveryStatus.text =
            "Enter the backend server URL first."

        Toast.makeText(
            this,
            "Server URL is required",
            Toast.LENGTH_SHORT
        ).show()

        return
    }


    // ========================================================
    // SET SERVER URL
    // ========================================================

    ApiClient.updateBaseUrl(
        this,
        serverUrl
    )


    // ========================================================
    // CREATE API SERVICE
    // ========================================================

    val service =
        ApiClient.getService(this)


    if (service == null) {

        binding.txtRecoveryStatus.text =
            "Unable to create API connection."

        return
    }


    // ========================================================
    // UI
    // ========================================================

    binding.btnFindDevice.isEnabled =
        false

    binding.txtRecoveryStatus.text =
        "Locating device..."


    // ========================================================
    // API REQUEST
    // ========================================================

    Log.d(
    TAG,
    "RECOVERY REQUEST: " +
            "server=[$serverUrl], " +
            "phone=[$phoneNumber], " +
            "code=[$recoveryCode]"
)

    service.locateByRecoveryCode(

        RecoveryRequest(
            phoneNumber = phoneNumber,
            recoveryCode = recoveryCode
        )

    ).enqueue(

        object :
            Callback<RecoveryLocationResponse> {

            override fun onResponse(
                call: Call<RecoveryLocationResponse>,
                response: Response<RecoveryLocationResponse>
            ) {

                binding.btnFindDevice.isEnabled =
                    true


                // =================================================
                // HTTP ERROR
                // =================================================

                if (!response.isSuccessful) {

    val errorBody =
        try {
            response.errorBody()?.string()
        } catch (e: Exception) {
            null
        }

    Log.e(
        TAG,
        "RECOVERY HTTP ERROR: " +
                "code=${response.code()}, " +
                "message=${response.message()}, " +
                "body=$errorBody"
    )

    binding.txtRecoveryStatus.text =
        "Recovery failed: HTTP ${response.code()}\n$errorBody"

    return
}


                // =================================================
                // RESPONSE
                // =================================================

                val result =
                    response.body()


                if (result == null) {

                    binding.txtRecoveryStatus.text =
                        "Empty response from server."

                    return
                }


                Log.d(
                    TAG,
                    "Recovery response: $result"
                )


                // =================================================
                // DEVICE FOUND BUT NO LOCATION
                // =================================================

                if (
                    !result.locationAvailable ||
                    result.latitude == null ||
                    result.longitude == null
                ) {

                    binding.txtRecoveryStatus.text =
                        result.message
                            ?: "Device found, but no location is currently available."

                    return
                }


                // =================================================
                // SHOW LOCATION
                // =================================================

                showRecoveredDeviceLocation(
                    result
                )
            }


            override fun onFailure(
                call: Call<RecoveryLocationResponse>,
                t: Throwable
            ) {

                binding.btnFindDevice.isEnabled =
                    true


                Log.e(
                    TAG,
                    "Recovery request failed",
                    t
                )


                binding.txtRecoveryStatus.text =
                    "Connection failed: ${t.message}"
            }
        }
    )
}

    // ============================================================
    // SHOW RECOVERED DEVICE
    // ============================================================

    private fun showRecoveredDeviceLocation(
        result: RecoveryLocationResponse
    ) {

        val latitude =
            result.latitude ?: return

        val longitude =
            result.longitude ?: return

        val accuracy =
            result.accuracy ?: 0.0


        // ========================================================
        // VALIDATE COORDINATES
        // ========================================================

        if (
            latitude == 0.0 &&
            longitude == 0.0
        ) {

            binding.txtRecoveryStatus.text =
                "Server returned an invalid location."

            return
        }


        val position =
            LatLng(
                latitude,
                longitude
            )


        // ========================================================
        // MAP
        // ========================================================

        googleMap?.let { map ->

            // Remove previous recovery marker
            recoveryMarker?.remove()

            recoveryCircle?.remove()


            // ====================================================
            // RECOVERY MARKER
            // ====================================================

            recoveryMarker =
                map.addMarker(

                    MarkerOptions()
                        .position(
                            position
                        )
                        .title(
                            result.deviceName
                                ?: result.deviceId
                                ?: "Recovered Device"
                        )
                        .snippet(
                            "Source: ${
                                result.source ?: "UNKNOWN"
                            } | Accuracy: ${
                                "%.1f".format(
                                    accuracy
                                )
                            } m"
                        )
                        .icon(
                            BitmapDescriptorFactory
                                .defaultMarker(
                                    BitmapDescriptorFactory
                                        .HUE_RED
                                )
                        )
                )


            // ====================================================
            // ACCURACY CIRCLE
            // ====================================================

            recoveryCircle =
                map.addCircle(

                    CircleOptions()
                        .center(
                            position
                        )
                        .radius(
                            accuracy
                        )
                        .fillColor(
                            Color.parseColor(
                                "#26EF4444"
                            )
                        )
                        .strokeColor(
                            Color.parseColor(
                                "#EF4444"
                            )
                        )
                        .strokeWidth(
                            2f
                        )
                )


            // ====================================================
            // MOVE CAMERA
            // ====================================================

            map.animateCamera(

                CameraUpdateFactory
                    .newLatLngZoom(
                        position,
                        16f
                    )
            )
        }


        // ========================================================
        // RECOVERY STATUS
        // ========================================================

        val deviceName =
            result.deviceName
                ?: result.deviceId
                ?: "Unknown Device"


        val source =
            result.source
                ?: "UNKNOWN"


        binding.txtRecoveryStatus.text =
            "Device found: $deviceName\n" +
            "Source: $source\n" +
            "Accuracy: ${
                "%.1f".format(accuracy)
            } meters"


        // ========================================================
        // LOCATION STATUS
        // ========================================================

        binding.txtLocationSource.text =
            "Source: $source"


        binding.txtLocationCoordinates.text =
            "Latitude: %.6f\nLongitude: %.6f"
                .format(
                    latitude,
                    longitude
                )


        binding.txtLocationAccuracy.text =
            "Accuracy: %.1f meters"
                .format(
                    accuracy
                )


        // ========================================================
        // MAP STATUS
        // ========================================================

        binding.txtMapSource.text =
            "Recovery: $source"


        binding.txtMapDetails.text =
            "Recovered Device: $deviceName\n" +
            "Latitude: %.6f\n".format(
                latitude
            ) +
            "Longitude: %.6f\n".format(
                longitude
            ) +
            "Accuracy: %.1f meters".format(
                accuracy
            )


        Log.d(
            TAG,
            "Recovered device location: " +
            "$latitude, $longitude " +
            "accuracy=$accuracy"
        )
    }


    // ============================================================
    // MAP READY
    // ============================================================

    override fun onMapReady(
        map: GoogleMap
    ) {

        googleMap = map


        googleMap?.uiSettings
            ?.isZoomControlsEnabled = true

        googleMap?.uiSettings
            ?.isCompassEnabled = true

        googleMap?.uiSettings
            ?.isMyLocationButtonEnabled = true


        // Default Bangalore position

        val defaultLatLng =
            LatLng(
                12.9250,
                77.5460
            )


        googleMap?.moveCamera(

            CameraUpdateFactory
                .newLatLngZoom(
                    defaultLatLng,
                    13f
                )
        )


        if (hasLocationPermission()) {

            try {

                googleMap?.isMyLocationEnabled =
                    true

                getLastKnownLocation()

                startGpsUpdates()

            } catch (
                e: SecurityException
            ) {

                e.printStackTrace()
            }
        }
    }


    // ============================================================
    // LOCATION PERMISSION
    // ============================================================

    private fun hasLocationPermission(): Boolean {

        val fineGranted =
            ContextCompat.checkSelfPermission(
                this,
                Manifest.permission.ACCESS_FINE_LOCATION
            ) == PackageManager.PERMISSION_GRANTED


        val coarseGranted =
            ContextCompat.checkSelfPermission(
                this,
                Manifest.permission.ACCESS_COARSE_LOCATION
            ) == PackageManager.PERMISSION_GRANTED


        return fineGranted || coarseGranted
    }


    // ============================================================
    // LOCATION REQUEST
    // ============================================================

    private fun createLocationRequest() {

        locationRequest =
            LocationRequest.Builder(
                Priority.PRIORITY_HIGH_ACCURACY,
                GPS_UPDATE_INTERVAL
            )
                .setMinUpdateIntervalMillis(
                    GPS_FASTEST_INTERVAL
                )
                .setWaitForAccurateLocation(
                    false
                )
                .build()


        locationCallback =
            object : LocationCallback() {

                override fun onLocationResult(
                    locationResult: LocationResult
                ) {

                    for (
                        location in
                        locationResult.locations
                    ) {

                        showGpsLocation(
                            location
                        )
                    }
                }
            }
    }


    // ============================================================
    // START GPS
    // ============================================================

    private fun startGpsUpdates() {

        if (gpsUpdatesRunning) {
            return
        }


        if (!hasLocationPermission()) {
            return
        }


        if (!::locationRequest.isInitialized) {

            createLocationRequest()
        }


        try {

            fusedLocationClient
                .requestLocationUpdates(

                    locationRequest,

                    locationCallback,

                    Looper.getMainLooper()
                )


            gpsUpdatesRunning = true


            binding.txtGpsStatus.text =
                "GPS: Active"

        } catch (
            e: SecurityException
        ) {

            e.printStackTrace()

            binding.txtGpsStatus.text =
                "GPS: Permission denied"
        }
    }


    // ============================================================
    // STOP GPS
    // ============================================================

    private fun stopGpsUpdates() {

        if (!gpsUpdatesRunning) {
            return
        }


        if (::locationCallback.isInitialized) {

            fusedLocationClient
                .removeLocationUpdates(
                    locationCallback
                )
        }


        gpsUpdatesRunning = false


        binding.txtGpsStatus.text =
            "GPS: Stopped"
    }


    // ============================================================
    // LAST LOCATION
    // ============================================================

    private fun getLastKnownLocation() {

        if (!hasLocationPermission()) {
            return
        }


        try {

            fusedLocationClient
                .lastLocation
                .addOnSuccessListener {

                    location: Location? ->

                    if (location != null) {

                        showGpsLocation(
                            location
                        )

                    } else {

                        binding.txtGpsStatus.text =
                            "GPS: Waiting for location fix"
                    }
                }

                .addOnFailureListener {

                    binding.txtGpsStatus.text =
                        "GPS: Unable to get location"
                }

        } catch (
            e: SecurityException
        ) {

            e.printStackTrace()
        }
    }


    // ============================================================
    // SHOW GPS
    // ============================================================

    private fun showGpsLocation(
        location: Location
    ) {

        val latitude =
            location.latitude

        val longitude =
            location.longitude

        val accuracy =
            location.accuracy


        if (
            latitude == 0.0 &&
            longitude == 0.0
        ) {

            return
        }


        val gpsLatLng =
            LatLng(
                latitude,
                longitude
            )


        googleMap?.let { map ->

            gpsMarker?.remove()


            gpsMarker =
                map.addMarker(

                    MarkerOptions()
                        .position(
                            gpsLatLng
                        )
                        .title(
                            "My Vivo Y51"
                        )
                        .snippet(
                            "GPS Location"
                        )
                        .icon(
                            BitmapDescriptorFactory
                                .defaultMarker(
                                    BitmapDescriptorFactory
                                        .HUE_BLUE
                                )
                        )
                )


            gpsCircle?.remove()


            gpsCircle =
                map.addCircle(

                    CircleOptions()
                        .center(
                            gpsLatLng
                        )
                        .radius(
                            accuracy.toDouble()
                        )
                        .fillColor(
                            Color.parseColor(
                                "#263B82F6"
                            )
                        )
                        .strokeColor(
                            Color.parseColor(
                                "#3B82F6"
                            )
                        )
                        .strokeWidth(
                            2f
                        )
                )


            map.animateCamera(

                CameraUpdateFactory
                    .newLatLngZoom(
                        gpsLatLng,
                        16f
                    )
            )
        }


        binding.txtLocationSource.text =
            "Source: GPS"


        binding.txtLocationCoordinates.text =
            "Latitude: %.6f\nLongitude: %.6f"
                .format(
                    latitude,
                    longitude
                )


        binding.txtLocationAccuracy.text =
            "Accuracy: %.1f meters"
                .format(
                    accuracy
                )


        binding.txtGpsStatus.text =
            "GPS: Active"


        binding.txtMapSource.text =
            "Source: GPS"


        binding.txtMapDetails.text =
            "GPS Coordinate: " +
            "$latitude, $longitude\n" +
            "Accuracy: ${accuracy}m"
    }


    // ============================================================
    // RECEIVERS
    // ============================================================

    private fun setupReceivers() {

        locationReceiver =
            object : BroadcastReceiver() {

                override fun onReceive(
                    context: Context?,
                    intent: Intent?
                ) {

                    if (
                        intent == null ||
                        intent.action !=
                        "com.locator.device.LOCATION_UPDATE"
                    ) {

                        return
                    }


                    val source =
                        intent.getStringExtra(
                            "source"
                        ) ?: "UNKNOWN"


                    val timestamp =
                        intent.getLongExtra(
                            "timestamp",
                            System.currentTimeMillis()
                        )


                    val timeStr =
                        SimpleDateFormat(
                            "HH:mm:ss",
                            Locale.getDefault()
                        ).format(
                            Date(timestamp)
                        )


                    // =================================================
                    // GPS
                    // =================================================

                    val gpsLat =
                        intent.getDoubleExtra(
                            "gps_lat",
                            0.0
                        )


                    val gpsLon =
                        intent.getDoubleExtra(
                            "gps_lon",
                            0.0
                        )


                    val gpsAcc =
                        intent.getDoubleExtra(
                            "gps_acc",
                            0.0
                        )


                    // =================================================
                    // CELL ESTIMATE
                    // =================================================

                    val estLat =
                        intent.getDoubleExtra(
                            "est_lat",
                            0.0
                        )


                    val estLon =
                        intent.getDoubleExtra(
                            "est_lon",
                            0.0
                        )


                    val estAcc =
                        intent.getDoubleExtra(
                            "est_acc",
                            0.0
                        )


                    // =================================================
                    // CELL INFORMATION
                    // =================================================

                    val networkType =
                        intent.getStringExtra(
                            "network_type"
                        ) ?: "UNKNOWN"


                    val mcc =
                        intent.getIntExtra(
                            "mcc",
                            0
                        )


                    val mnc =
                        intent.getIntExtra(
                            "mnc",
                            0
                        )


                    val lac =
                        intent.getIntExtra(
                            "lac",
                            0
                        )


                    val tac =
                        intent.getIntExtra(
                            "tac",
                            lac
                        )


                    val cellId =
                        intent.getIntExtra(
                            "cell_id",
                            0
                        )


                    val rssi =
                        intent.getIntExtra(
                            "rssi",
                            -100
                        )


                    val neighborCount =
                        intent.getIntExtra(
                            "neighbor_count",
                            0
                        )


                    // =================================================
                    // UPDATE UI
                    // =================================================

                    mainHandler.post {

                        binding.txtNetworkType.text =
                            "Network: $networkType"


                        binding.txtMccMnc.text =
                            "MCC: ${formatCellValue(mcc)}    " +
                            "MNC: ${formatCellValue(mnc)}"


                        binding.txtTac.text =
                            "TAC/LAC: " +
                            "${formatCellValue(tac)}"


                        binding.txtCellId.text =
                            "Cell ID: " +
                            "${formatCellValue(cellId)}"


                        binding.txtSignal.text =
                            "Signal: ${rssi} dBm"


                        binding.txtMapSource.text =
                            "Source: $source"


                        // =================================================
                        // GPS MARKER
                        // =================================================

                        googleMap?.let { map ->

                            if (
                                gpsLat != 0.0 &&
                                gpsLon != 0.0
                            ) {

                                val gpsLatLng =
                                    LatLng(
                                        gpsLat,
                                        gpsLon
                                    )


                                gpsMarker?.remove()


                                gpsMarker =
                                    map.addMarker(

                                        MarkerOptions()
                                            .position(
                                                gpsLatLng
                                            )
                                            .title(
                                                "GPS Position"
                                            )
                                            .snippet(
                                                "GPS location"
                                            )
                                            .icon(
                                                BitmapDescriptorFactory
                                                    .defaultMarker(
                                                        BitmapDescriptorFactory
                                                            .HUE_BLUE
                                                    )
                                            )
                                    )


                                gpsCircle?.remove()


                                gpsCircle =
                                    map.addCircle(

                                        CircleOptions()
                                            .center(
                                                gpsLatLng
                                            )
                                            .radius(
                                                gpsAcc
                                            )
                                            .fillColor(
                                                Color.parseColor(
                                                    "#263B82F6"
                                                )
                                            )
                                            .strokeColor(
                                                Color.parseColor(
                                                    "#3B82F6"
                                                )
                                            )
                                            .strokeWidth(
                                                2f
                                            )
                                    )


                                if (
                                    source == "GPS"
                                ) {

                                    map.animateCamera(

                                        CameraUpdateFactory
                                            .newLatLngZoom(
                                                gpsLatLng,
                                                15f
                                            )
                                    )
                                }


                                binding.txtMapDetails.text =
                                    "GPS: %.6f, %.6f\n"
                                        .format(
                                            gpsLat,
                                            gpsLon
                                        ) +
                                    "Accuracy: %.1fm | " +
                                    "Time: $timeStr"
                            }


                            // =================================================
                            // CELL ESTIMATE MARKER
                            // =================================================

                            if (
                                estLat != 0.0 &&
                                estLon != 0.0
                            ) {

                                val estLatLng =
                                    LatLng(
                                        estLat,
                                        estLon
                                    )


                                estMarker?.remove()


                                estMarker =
                                    map.addMarker(

                                        MarkerOptions()
                                            .position(
                                                estLatLng
                                            )
                                            .title(
                                                "Cell Tower Estimate"
                                            )
                                            .snippet(
                                                "Cell ID: $cellId"
                                            )
                                            .icon(
                                                BitmapDescriptorFactory
                                                    .defaultMarker(
                                                        BitmapDescriptorFactory
                                                            .HUE_GREEN
                                                    )
                                            )
                                    )


                                estCircle?.remove()


                                estCircle =
    map.addCircle(

        CircleOptions()
            .center(
                estLatLng
            )
            .radius(
                estAcc.toDouble()
            )
            .fillColor(
                Color.parseColor(
                    "#2610B981"
                )
            )
            .strokeColor(
                Color.parseColor(
                    "#10B981"
                )
            )
            .strokeWidth(
                2f
            )
    )
                                }
                        }


                        // =================================================
                        // LOCATION SUMMARY
                        // =================================================

                        if (
                            source == "GPS" ||
                            source == "NETWORK"
                        ) {

                            binding.txtLocationSource.text =
                                "Source: $source"


                            if (
                                gpsLat != 0.0 &&
                                gpsLon != 0.0
                            ) {

                                binding.txtLocationCoordinates.text =
                                    "Latitude: %.6f\nLongitude: %.6f"
                                        .format(
                                            gpsLat,
                                            gpsLon
                                        )


                                binding.txtLocationAccuracy.text =
                                    "Accuracy: %.1f meters"
                                        .format(
                                            gpsAcc
                                        )


                                binding.txtGpsStatus.text =
                                    "GPS: Active"
                            }
                        }


                        // =================================================
                        // CELL TOWER SOURCE
                        // =================================================

                        if (
                            source ==
                            "CELL_TOWER"
                        ) {

                            binding.txtLocationSource.text =
                                "Source: Cell Tower"


                            if (
                                estLat != 0.0 &&
                                estLon != 0.0
                            ) {

                                binding.txtLocationCoordinates.text =
                                    "Latitude: %.6f\nLongitude: %.6f"
                                        .format(
                                            estLat,
                                            estLon
                                        )


                                binding.txtLocationAccuracy.text =
                                    "Estimated radius: %.0f meters"
                                        .format(
                                            estAcc
                                        )
                            }


                            binding.txtGpsStatus.text =
                                "GPS: Unavailable / Cell fallback"
                        }


                        Log.d(
                            TAG,
                            "CELL DATA: " +
                            "network=$networkType, " +
                            "MCC=$mcc, " +
                            "MNC=$mnc, " +
                            "TAC=$tac, " +
                            "LAC=$lac, " +
                            "CellID=$cellId, " +
                            "RSSI=$rssi, " +
                            "neighbors=$neighborCount"
                        )
                    }
                }
            }


        // ========================================================
        // REGISTER LOCATION RECEIVER
        // ========================================================

        if (
            Build.VERSION.SDK_INT >=
            Build.VERSION_CODES.TIRAMISU
        ) {

            registerReceiver(

                locationReceiver,

                IntentFilter(
                    "com.locator.device.LOCATION_UPDATE"
                ),

                Context.RECEIVER_NOT_EXPORTED
            )

        } else {

            registerReceiver(

                locationReceiver,

                IntentFilter(
                    "com.locator.device.LOCATION_UPDATE"
                )
            )
        }


        // ========================================================
        // SERVER CAPACITY RECEIVER
        // ========================================================

        capacityReceiver =
            object : BroadcastReceiver() {

                override fun onReceive(
                    context: Context?,
                    intent: Intent?
                ) {

                    if (
                        intent != null &&
                        intent.action ==
                        "com.locator.device.SERVER_CAPACITY_REACHED"
                    ) {

                        val errorBody =
                            intent.getStringExtra(
                                "error_body"
                            ) ?: ""


                        handleCapacityError(
                            errorBody
                        )
                    }
                }
            }


        if (
            Build.VERSION.SDK_INT >=
            Build.VERSION_CODES.TIRAMISU
        ) {

            registerReceiver(

                capacityReceiver,

                IntentFilter(
                    "com.locator.device.SERVER_CAPACITY_REACHED"
                ),

                Context.RECEIVER_NOT_EXPORTED
            )

        } else {

            registerReceiver(

                capacityReceiver,

                IntentFilter(
                    "com.locator.device.SERVER_CAPACITY_REACHED"
                )
            )
        }
    }


    // ============================================================
    // FORMAT CELL VALUE
    // ============================================================

    private fun formatCellValue(
        value: Int
    ): String {

        return if (value == 0) {
            "--"
        } else {
            value.toString()
        }
    }


    // ============================================================
    // CAPACITY ERROR
    // ============================================================

    private fun handleCapacityError(
        errorBody: String
    ) {

        try {

            val mapType =
                object :
                    TypeToken<Map<String, Any>>() {}.type


            val errorData:
                    Map<String, Any> =
                gson.fromJson(
                    errorBody,
                    mapType
                )


            val serversList =
                errorData[
                    "alternative_servers"
                ] as List<*>?


            if (
                serversList != null &&
                serversList.isNotEmpty()
            ) {

                val servers =
                    serversList
                        .map {
                            it.toString()
                        }
                        .toTypedArray()


                mainHandler.post {

                    AlertDialog.Builder(this)

                        .setTitle(
                            "Server Limit Reached"
                        )

                        .setMessage(
                            "This backend node is capped at " +
                            "10 active devices. Please select " +
                            "an alternative server below:"
                        )

                        .setItems(
                            servers
                        ) { _, which ->

                            val selectedServer =
                                servers[which]


                            binding.editServerUrl
                                .setText(
                                    selectedServer
                                )


                            ApiClient.updateBaseUrl(
                                this,
                                selectedServer
                            )


                            Toast.makeText(
                                this,
                                "Switched to server: " +
                                selectedServer,
                                Toast.LENGTH_SHORT
                            ).show()


                            stopTrackingService()
                        }

                        .setCancelable(false)

                        .show()
                }
            }

        } catch (e: Exception) {

            Toast.makeText(
                this,
                "Capacity Limit Reached",
                Toast.LENGTH_LONG
            ).show()
        }
    }


    // ============================================================
    // START TRACKING SERVICE
    // ============================================================

    private fun startTrackingService() {

        val serverUrl =
            binding.editServerUrl
                .text
                .toString()
                .trim()


        val deviceId =
            binding.editDeviceId
                .text
                .toString()
                .trim()


        val rawPhone =
            binding.editPhoneNumber
                .text
                .toString()
                .trim()


        val selectedCodeOption =
            binding.spinnerCountryCode
                .selectedItem
                .toString()


        val countryCode =
            selectedCodeOption
                .split(" ")[0]


        val phoneNumber =
            if (rawPhone.isEmpty()) {
                null
            } else {
                countryCode + rawPhone
            }


        // ========================================================
        // ONLY DEVICE ID IS REQUIRED
        // ========================================================

        if (deviceId.isEmpty()) {

            Toast.makeText(
                this,
                "Please enter a Device ID",
                Toast.LENGTH_SHORT
            ).show()

            return
        }


        // ========================================================
        // SERVER URL IS OPTIONAL
        // ========================================================

        val validServerUrl =

            serverUrl.isNotEmpty() &&
            serverUrl != "http://" &&
            serverUrl != "https://"


        if (validServerUrl) {

            ApiClient.updateBaseUrl(
                this,
                serverUrl
            )
        }


        // ========================================================
        // SAVE CONFIGURATION
        // ========================================================

        val p =
            getSharedPreferences(
                "api_prefs",
                MODE_PRIVATE
            )


        p.edit()

            .putString(
                "device_id",
                deviceId
            )

            .putString(
                "phone_number",
                rawPhone
            )

            .putInt(
                "country_code_pos",
                binding.spinnerCountryCode
                    .selectedItemPosition
            )

            .apply()


        // ========================================================
        // START SERVICE
        // ========================================================

        val serviceIntent =
            Intent(
                this,
                LocationService::class.java
            ).apply {

                putExtra(
                    "device_id",
                    deviceId
                )

                putExtra(
                    "phone_number",
                    phoneNumber
                )
            }


        if (
            Build.VERSION.SDK_INT >=
            Build.VERSION_CODES.O
        ) {

            startForegroundService(
                serviceIntent
            )

        } else {

            startService(
                serviceIntent
            )
        }


        startGpsUpdates()


        // ========================================================
        // UPDATE UI
        // ========================================================

        isTrackingRunning = true


        binding.txtStatus.text =
            if (validServerUrl) {

                "Status: Tracking + Server Sync"

            } else {

                "Status: Local Tracking"
            }


        binding.txtStatus.setTextColor(
            ContextCompat.getColor(
                this,
                android.R.color.holo_green_dark
            )
        )


        binding.btnStartTracking.isEnabled =
            false


        binding.btnStopTracking.isEnabled =
            true


        binding.editServerUrl.isEnabled =
            false


        binding.editDeviceId.isEnabled =
            false


        binding.spinnerCountryCode.isEnabled =
            false


        binding.editPhoneNumber.isEnabled =
            false


        Toast.makeText(

            this,

            if (validServerUrl) {

                "Tracking Started"

            } else {

                "Local GPS + Cellular Tracking Started"
            },

            Toast.LENGTH_SHORT

        ).show()
    }


    // ============================================================
    // STOP TRACKING
    // ============================================================

    private fun stopTrackingService() {

        val serviceIntent =
            Intent(
                this,
                LocationService::class.java
            )


        stopService(
            serviceIntent
        )


        stopGpsUpdates()


        isTrackingRunning =
            false


        binding.txtStatus.text =
            "Status: Inactive"


        binding.txtStatus.setTextColor(
            ContextCompat.getColor(
                this,
                android.R.color.darker_gray
            )
        )


        binding.btnStartTracking.isEnabled =
            true


        binding.btnStopTracking.isEnabled =
            false


        binding.editServerUrl.isEnabled =
            true


        binding.editDeviceId.isEnabled =
            true


        binding.spinnerCountryCode.isEnabled =
            true


        binding.editPhoneNumber.isEnabled =
            true


        Toast.makeText(

            this,

            "Tracking Service Stopped",

            Toast.LENGTH_SHORT

        ).show()
    }


    // ============================================================
    // LOAD PREFERENCES
    // ============================================================

    private fun loadPreferences() {

        val p =
            getSharedPreferences(
                "api_prefs",
                MODE_PRIVATE
            )


        val savedUrl =
            ApiClient.getBaseUrl(
                this
            )


        binding.editServerUrl.setText(

            if (savedUrl.isEmpty()) {

                "http://"

            } else {

                savedUrl
            }
        )


        binding.editDeviceId.setText(

            p.getString(
                "device_id",
                ""
            )
        )


        binding.editPhoneNumber.setText(

            p.getString(
                "phone_number",
                ""
            )
        )


        binding.spinnerCountryCode.setSelection(

            p.getInt(
                "country_code_pos",
                0
            )
        )
    }


    // ============================================================
    // CACHE COUNT
    // ============================================================

    private fun startCacheCountMonitor() {

        val countRunnable =
            object : Runnable {

                override fun run() {

                    dbExecutor.execute {

                        try {

                            val count =
                                AppDatabase
                                    .getInstance(
                                        this@MainActivity
                                    )
                                    .locationDao()
                                    .getUnsyncedCount()


                            mainHandler.post {

                                binding.txtCacheCount.text =
                                    "Cached Unsynced Logs: $count"
                            }

                        } catch (
                            e: Exception
                        ) {

                            Log.e(
                                TAG,
                                "Cache count error",
                                e
                            )
                        }
                    }


                    mainHandler.postDelayed(
                        this,
                        3000
                    )
                }
            }


        mainHandler.post(
            countRunnable
        )
    }


    // ============================================================
    // PERMISSIONS
    // ============================================================

    private fun checkAndRequestPermissions(): Boolean {

        val permissionsNeeded =
            mutableListOf<String>()


        permissionsNeeded.add(
            Manifest.permission.ACCESS_FINE_LOCATION
        )


        permissionsNeeded.add(
            Manifest.permission.ACCESS_COARSE_LOCATION
        )


        permissionsNeeded.add(
            Manifest.permission.READ_PHONE_STATE
        )


        if (
            Build.VERSION.SDK_INT >=
            Build.VERSION_CODES.TIRAMISU
        ) {

            permissionsNeeded.add(
                Manifest.permission.POST_NOTIFICATIONS
            )
        }


        val listPermissionsNeeded =
            permissionsNeeded.filter {

                ContextCompat.checkSelfPermission(
                    this,
                    it
                ) != PackageManager.PERMISSION_GRANTED
            }


        if (
            listPermissionsNeeded.isNotEmpty()
        ) {

            ActivityCompat.requestPermissions(

                this,

                listPermissionsNeeded.toTypedArray(),

                PERMISSION_REQUEST_CODE
            )

            return false
        }


        return true
    }


    // ============================================================
    // PERMISSION RESULT
    // ============================================================

    override fun onRequestPermissionsResult(

        requestCode: Int,

        permissions: Array<out String>,

        grantResults: IntArray

    ) {

        super.onRequestPermissionsResult(

            requestCode,

            permissions,

            grantResults
        )


        if (
            requestCode ==
            PERMISSION_REQUEST_CODE
        ) {

            val allGranted =

                grantResults.isNotEmpty() &&

                grantResults.all {

                    it ==
                    PackageManager.PERMISSION_GRANTED
                }


            if (allGranted) {

                if (googleMap != null) {

                    try {

                        googleMap?.isMyLocationEnabled =
                            true

                    } catch (
                        e: SecurityException
                    ) {

                        e.printStackTrace()
                    }
                }


                getLastKnownLocation()


                startGpsUpdates()


                startTrackingService()

            } else {

                Toast.makeText(

                    this,

                    "Location, phone and notification " +
                    "permissions are required.",

                    Toast.LENGTH_LONG

                ).show()
            }
        }
    }


    // ============================================================
    // DESTROY
    // ============================================================

    override fun onDestroy() {

        stopGpsUpdates()


        locationReceiver?.let {

            try {

                unregisterReceiver(it)

            } catch (
                e: Exception
            ) {

                e.printStackTrace()
            }
        }


        capacityReceiver?.let {

            try {

                unregisterReceiver(it)

            } catch (
                e: Exception
            ) {

                e.printStackTrace()
            }
        }


        dbExecutor.shutdown()


        super.onDestroy()
    }
}