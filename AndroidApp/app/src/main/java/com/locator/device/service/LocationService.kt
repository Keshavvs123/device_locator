package com.locator.device.service

import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.location.Location
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.util.Log

import androidx.core.app.ActivityCompat
import androidx.core.app.NotificationCompat

import com.google.android.gms.location.FusedLocationProviderClient
import com.google.android.gms.location.LocationCallback
import com.google.android.gms.location.LocationRequest
import com.google.android.gms.location.LocationResult
import com.google.android.gms.location.LocationServices
import com.google.android.gms.location.Priority

import com.locator.device.MainActivity
import com.locator.device.R

import com.locator.device.api.ApiClient
import com.locator.device.api.model.LocationPayload
import com.locator.device.database.AppDatabase
import com.locator.device.database.LocationEntity
import com.locator.device.utils.CellInfoHelper
import com.google.gson.Gson

import retrofit2.Call
import retrofit2.Callback
import retrofit2.Response


class LocationService : Service() {

    companion object {

        private const val TAG =
            "LocationService"

        private const val CHANNEL_ID =
            "device_locator_location"

        private const val NOTIFICATION_ID =
            1001

        private const val LOCATION_INTERVAL =
            5000L

        private const val FASTEST_INTERVAL =
            3000L

        private const val CELL_FALLBACK_INTERVAL =
            10000L
    }


    // ============================================================
    // LOCATION
    // ============================================================

    private lateinit var fusedLocationClient:
            FusedLocationProviderClient

    private lateinit var locationRequest:
            LocationRequest

    private lateinit var locationCallback:
            LocationCallback


    // ============================================================
    // HANDLER
    // ============================================================

    private val handler =
        Handler(
            Looper.getMainLooper()
        )

    private var periodicRunnable:
            Runnable? = null


    // ============================================================
    // DATABASE
    // ============================================================

    private lateinit var database:
            AppDatabase


    // ============================================================
    // STATE
    // ============================================================

    private var deviceId:
            String = ""

    private var phoneNumber:
            String? = null

    private var lastLocation:
            Location? = null


    // ============================================================
    // SERVICE CREATED
    // ============================================================

    override fun onCreate() {

        super.onCreate()

        Log.d(
            TAG,
            "LocationService created"
        )

        database =
            AppDatabase.getInstance(
                applicationContext
            )

        fusedLocationClient =
            LocationServices
                .getFusedLocationProviderClient(
                    this
                )

        createNotificationChannel()

        createLocationRequest()

        createLocationCallback()
    }


    // ============================================================
    // START SERVICE
    // ============================================================

    override fun onStartCommand(
        intent: Intent?,
        flags: Int,
        startId: Int
    ): Int {

        Log.d(
            TAG,
            "LocationService started"
        )

        deviceId =
            intent?.getStringExtra(
                "device_id"
            )
                ?: getStoredDeviceId()

        phoneNumber =
            intent?.getStringExtra(
                "phone_number"
            )
                ?: getStoredPhoneNumber()

        startForeground(
            NOTIFICATION_ID,
            createNotification()
        )

        startLocationUpdates(
            deviceId,
            phoneNumber
        )

        startCellFallbackTimer()

        return START_STICKY
    }


    // ============================================================
    // GET STORED DEVICE ID
    // ============================================================

    private fun getStoredDeviceId():
            String {

        val preferences =
            getSharedPreferences(
                "device_locator",
                Context.MODE_PRIVATE
            )

        return preferences.getString(
            "device_id",
            "android_device"
        ) ?: "android_device"
    }


    // ============================================================
    // GET STORED PHONE
    // ============================================================

    private fun getStoredPhoneNumber():
            String? {

        val preferences =
            getSharedPreferences(
                "device_locator",
                Context.MODE_PRIVATE
            )

        return preferences.getString(
            "phone_number",
            null
        )
    }


    // ============================================================
    // LOCATION REQUEST
    // ============================================================

    private fun createLocationRequest() {

        locationRequest =
            LocationRequest.Builder(

                Priority.PRIORITY_HIGH_ACCURACY,

                LOCATION_INTERVAL

            )
                .setMinUpdateIntervalMillis(
                    FASTEST_INTERVAL
                )
                .setWaitForAccurateLocation(
                    false
                )
                .build()
    }


    // ============================================================
    // LOCATION CALLBACK
    // ============================================================

    private fun createLocationCallback() {

        locationCallback =
            object : LocationCallback() {

                override fun onLocationResult(
                    result: LocationResult
                ) {

                    super.onLocationResult(
                        result
                    )

                    val location =
                        result.lastLocation

                    if (location == null) {

                        Log.w(
                            TAG,
                            "Location result was null"
                        )

                        processUpdate(
                            null
                        )

                        return
                    }

                    lastLocation =
                        location

                    Log.d(
                        TAG,
                        "GPS location: " +
                                "${location.latitude}, " +
                                "${location.longitude}, " +
                                "accuracy=${location.accuracy}"
                    )

                    processUpdate(
                        location
                    )
                }
            }
    }


    // ============================================================
    // START GPS LOCATION
    // ============================================================

    private fun startLocationUpdates(
        deviceId: String,
        phoneNumber: String?
    ) {

        if (
            ActivityCompat.checkSelfPermission(
                this,
                Manifest.permission.ACCESS_FINE_LOCATION
            ) != PackageManager.PERMISSION_GRANTED
            &&
            ActivityCompat.checkSelfPermission(
                this,
                Manifest.permission.ACCESS_COARSE_LOCATION
            ) != PackageManager.PERMISSION_GRANTED
        ) {

            Log.e(
                TAG,
                "Location permission not granted"
            )

            return
        }

        fusedLocationClient
            .requestLocationUpdates(

                locationRequest,

                locationCallback,

                Looper.getMainLooper()
            )
            .addOnSuccessListener {

                Log.d(
                    TAG,
                    "GPS location updates started"
                )
            }
            .addOnFailureListener { e ->

                Log.e(
                    TAG,
                    "Failed to start GPS updates",
                    e
                )
            }
    }


    // ============================================================
    // CELL FALLBACK TIMER
    // ============================================================

    private fun startCellFallbackTimer() {

        stopCellFallbackTimer()

        periodicRunnable =
            object : Runnable {

                override fun run() {

                    try {

                        Log.d(
                            TAG,
                            "Running cellular telemetry scan"
                        )

                        val location =
                            lastLocation

                        val gpsIsOld =
                            location == null ||
                                    (
                                            System.currentTimeMillis()
                                                    - location.time
                                            ) > CELL_FALLBACK_INTERVAL

                        if (gpsIsOld) {

                            Log.d(
                                TAG,
                                "GPS inactive. " +
                                        "Running cellular fallback scan."
                            )

                            processUpdate(
                                location
                            )
                        }

                    } catch (e: Exception) {

                        Log.e(
                            TAG,
                            "Cell fallback error",
                            e
                        )
                    }

                    handler.postDelayed(
                        this,
                        CELL_FALLBACK_INTERVAL
                    )
                }
            }

        handler.postDelayed(
            periodicRunnable!!,
            CELL_FALLBACK_INTERVAL
        )
    }


    // ============================================================
    // STOP CELL TIMER
    // ============================================================

    private fun stopCellFallbackTimer() {

        periodicRunnable?.let {

            handler.removeCallbacks(
                it
            )
        }

        periodicRunnable =
            null
    }


    // ============================================================
    // PROCESS LOCATION + CELL DATA
    // ============================================================

    private fun processUpdate(
        location: Location?
    ) {

        try {

            // ====================================================
            // BATTERY
            // ====================================================

            val batteryLevel =
                getBatteryLevel()


            // ====================================================
            // SERVING CELL
            // ====================================================

            val networkInfo =
                CellInfoHelper
                    .getServingCell(
                        this,
                        batteryLevel
                    )


            // ====================================================
            // NEIGHBOR CELLS
            // ====================================================

            val neighbors =
                CellInfoHelper
                    .getNeighboringCells(
                        this
                    )


            Log.d(
                TAG,
                "Cell scan: " +
                        "type=${networkInfo.type}, " +
                        "MCC=${networkInfo.mcc}, " +
                        "MNC=${networkInfo.mnc}, " +
                        "TAC=${networkInfo.lac}, " +
                        "CellID=${networkInfo.cellId}, " +
                        "RSSI=${networkInfo.rssi}, " +
                        "neighbors=${neighbors.size}"
            )


            // ====================================================
            // GPS
            // ====================================================

            val gpsData =
                if (location != null) {

                    LocationPayload.GPSData(

                        lat =
                            location.latitude,

                        lon =
                            location.longitude,

                        accuracy =
                            location.accuracy.toDouble(),

                        speed =
                            location.speed.toDouble()
                    )

                } else {

                    null
                }


            // ====================================================
            // DEVICE NAME
            // ====================================================

            val deviceName =
                "${Build.MODEL} (API ${Build.VERSION.SDK_INT})"


            // ====================================================
            // PAYLOAD
            // ====================================================

            val payload =
                LocationPayload(

                    deviceId =
                        deviceId,

                    deviceName =
                        deviceName,

                    phoneNumber =
                        phoneNumber,

                    timestamp =
                        System.currentTimeMillis(),

                    gps =
                        gpsData,

                    network =
                        networkInfo,

                    neighbors =
                        neighbors,

                    isOnline =
                        true
                )


            // ====================================================
            // SAVE LOCALLY
            // ====================================================

            saveLocationLocally(
                payload
            )


            // ====================================================
            // SEND TO BACKEND
            // ====================================================

            sendLocationToServer(
                payload
            )


            // ====================================================
            // BROADCAST TELEMETRY
            // ====================================================

            broadcastTelemetry(
                payload,
                location
            )

        } catch (e: Exception) {

            Log.e(
                TAG,
                "Failed processing location update",
                e
            )
        }
    }


    // ============================================================
    // SAVE LOCATION LOCALLY
    // ============================================================

    private fun saveLocationLocally(
        payload: LocationPayload
    ) {

        try {

            val gps =
                payload.gps

            if (gps == null) {
                return
            }

            val gson = Gson()
            val payloadJson = gson.toJson(payload)

            val entity =
                LocationEntity(
                    deviceId =
                        payload.deviceId,

                    timestamp =
                        payload.timestamp,

                    payloadJson =
                        payloadJson,

                    isSynced =
                        false
                )

            database
                .locationDao()
                .insert(
                    entity
                )

        } catch (e: Exception) {

            Log.e(
                TAG,
                "Failed saving location locally",
                e
            )
        }
    }


    // ============================================================
    // SEND LOCATION TO SERVER
    // ============================================================

    private fun sendLocationToServer(
        payload: LocationPayload
    ) {

        try {

            val apiService =
                ApiClient.getService(
                    this
                )

            if (apiService == null) {

                Log.e(
                    TAG,
                    "API service unavailable. " +
                            "Check the configured server URL."
                )

                return
            }


            Log.d(
                TAG,
                "Uploading location: " +
                        "device=${payload.deviceId}, " +
                        "MCC=${payload.network?.mcc}, " +
                        "MNC=${payload.network?.mnc}, " +
                        "TAC=${payload.network?.lac}, " +
                        "CellID=${payload.network?.cellId}, " +
                        "RSSI=${payload.network?.rssi}"
            )


            apiService
                .postLocation(
                    payload
                )
                .enqueue(

                    object :
                        Callback<com.locator.device.api.model.ApiResponse> {

                        override fun onResponse(

                            call:
                                Call<com.locator.device.api.model.ApiResponse>,

                            response:
                                Response<com.locator.device.api.model.ApiResponse>

                        ) {

                            if (
                                response.isSuccessful
                            ) {

                                val body =
                                    response.body()

                                Log.d(
                                    TAG,
                                    "Location uploaded successfully: " +
                                            "status=${body?.status}"
                                )

                            } else {

                                Log.e(
                                    TAG,
                                    "Location upload failed: " +
                                            "HTTP ${response.code()} " +
                                            "${response.message()}"
                                )
                            }
                        }


                        override fun onFailure(

                            call:
                                Call<com.locator.device.api.model.ApiResponse>,

                            t:
                                Throwable

                        ) {

                            Log.e(
                                TAG,
                                "Location upload network failure",
                                t
                            )
                        }
                    }
                )

        } catch (e: Exception) {

            Log.e(
                TAG,
                "Unable to upload location",
                e
            )
        }
    }


    // ============================================================
    // BROADCAST TELEMETRY
    // ============================================================

    private fun broadcastTelemetry(
        payload: LocationPayload,
        location: Location?
    ) {

        val network =
            payload.network


        val source =
            if (location != null) {

                if (
                    location.accuracy <= 25.0
                ) {

                    "GPS"

                } else {

                    "NETWORK"
                }

            } else {

                "CELL_TOWER"
            }


        val intent =
            Intent(
                "com.locator.device.LOCATION_UPDATE"
            )


        intent.setPackage(
            packageName
        )


        // ========================================================
        // GPS
        // ========================================================

        if (location != null) {

            intent.putExtra(
                "latitude",
                location.latitude
            )

            intent.putExtra(
                "longitude",
                location.longitude
            )

            intent.putExtra(
                "accuracy",
                location.accuracy
            )

            intent.putExtra(
                "speed",
                location.speed
            )
        }


        // ========================================================
        // CELLULAR
        // ========================================================

        intent.putExtra(
            "source",
            source
        )

        intent.putExtra(
            "network_type",
            network?.type ?: "UNKNOWN"
        )

        intent.putExtra(
            "mcc",
            network?.mcc ?: 0
        )

        intent.putExtra(
            "mnc",
            network?.mnc ?: 0
        )

        intent.putExtra(
            "lac",
            network?.lac ?: 0
        )

        intent.putExtra(
            "tac",
            network?.lac ?: 0
        )

        intent.putExtra(
            "cell_id",
            network?.cellId ?: 0
        )

        intent.putExtra(
            "rssi",
            network?.rssi ?: -100
        )

        intent.putExtra(
            "battery",
            network?.battery ?: 0
        )

        intent.putExtra(
            "neighbor_count",
            payload.neighbors?.size ?: 0
        )


        // ========================================================
        // BROADCAST
        // ========================================================

        sendBroadcast(
            intent
        )


        Log.d(
            TAG,
            "Broadcasted telemetry: " +
                    "source=$source, " +
                    "type=${network?.type}, " +
                    "MCC=${network?.mcc}, " +
                    "MNC=${network?.mnc}, " +
                    "TAC=${network?.lac}, " +
                    "CellID=${network?.cellId}, " +
                    "RSSI=${network?.rssi}, " +
                    "neighbors=${payload.neighbors?.size ?: 0}"
        )
    }


    // ============================================================
    // BATTERY LEVEL
    // ============================================================

    private fun getBatteryLevel():
            Int {

        return try {

            val batteryManager =
                getSystemService(
                    Context.BATTERY_SERVICE
                ) as android.os.BatteryManager

            batteryManager.getIntProperty(
                android.os.BatteryManager
                    .BATTERY_PROPERTY_CAPACITY
            )

        } catch (e: Exception) {

            0
        }
    }


    // ============================================================
    // NOTIFICATION CHANNEL
    // ============================================================

    private fun createNotificationChannel() {

        if (
            Build.VERSION.SDK_INT >=
            Build.VERSION_CODES.O
        ) {

            val channel =
                NotificationChannel(

                    CHANNEL_ID,

                    "Device Location",

                    NotificationManager
                        .IMPORTANCE_LOW
                )


            channel.description =
                "Device location and cellular telemetry"


            val manager =
                getSystemService(
                    NotificationManager::class.java
                )


            manager.createNotificationChannel(
                channel
            )
        }
    }


    // ============================================================
    // NOTIFICATION
    // ============================================================

    private fun createNotification():
            Notification {

        val intent =
            Intent(
                this,
                MainActivity::class.java
            )


        val pendingIntent =
            PendingIntent.getActivity(

                this,

                0,

                intent,

                PendingIntent.FLAG_UPDATE_CURRENT or
                        PendingIntent.FLAG_IMMUTABLE
            )


        return NotificationCompat
            .Builder(
                this,
                CHANNEL_ID
            )
            .setContentTitle(
                "Device Locator"
            )
            .setContentText(
                "Collecting GPS and cellular telemetry..."
            )
            .setSmallIcon(
                android.R.drawable.ic_menu_compass
            )
            .setContentIntent(
                pendingIntent
            )
            .setOngoing(
                true
            )
            .build()
    }


    // ============================================================
    // SERVICE DESTROYED
    // ============================================================

    override fun onDestroy() {

        Log.d(
            TAG,
            "LocationService destroyed"
        )


        stopCellFallbackTimer()


        try {

            fusedLocationClient
                .removeLocationUpdates(
                    locationCallback
                )

        } catch (e: Exception) {

            Log.e(
                TAG,
                "Failed stopping location updates",
                e
            )
        }


        super.onDestroy()
    }


    // ============================================================
    // BIND
    // ============================================================

    override fun onBind(
        intent: Intent?
    ): IBinder? {

        return null
    }
}