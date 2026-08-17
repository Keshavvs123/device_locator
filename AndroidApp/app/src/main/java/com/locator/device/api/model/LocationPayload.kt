package com.locator.device.api.model

import com.google.gson.annotations.SerializedName

data class LocationPayload(

    @SerializedName("device_id")
    val deviceId: String,

    @SerializedName("device_name")
    val deviceName: String,

    @SerializedName("phone_number")
    val phoneNumber: String?,

    @SerializedName("timestamp")
    val timestamp: Long,

    @SerializedName("gps")
    var gps: GPSData?,

    @SerializedName("network")
    var network: NetworkData?,

    @SerializedName("neighbors")
    var neighbors: List<NeighborData>?,

    @SerializedName("is_online")
    var isOnline: Boolean

) {

    // ============================================================
    // GPS
    // ============================================================

    data class GPSData(

        @SerializedName("lat")
        val lat: Double,

        @SerializedName("lon")
        val lon: Double,

        @SerializedName("accuracy")
        val accuracy: Double,

        @SerializedName("speed")
        val speed: Double
    )


    // ============================================================
    // SERVING NETWORK CELL
    // ============================================================

    data class NetworkData(

        @SerializedName("type")
        val type: String,

        @SerializedName("battery")
        val battery: Int,

        @SerializedName("cell_id")
        val cellId: Int,

        @SerializedName("lac")
        val lac: Int,

        @SerializedName("mcc")
        val mcc: Int,

        @SerializedName("mnc")
        val mnc: Int,

        @SerializedName("rssi")
        val rssi: Int,

        // LTE / 5G information
        @SerializedName("pci")
        val pci: Int = 0,

        @SerializedName("rsrp")
        val rsrp: Int = 0,

        @SerializedName("rsrq")
        val rsrq: Int = 0
    )


    // ============================================================
    // NEIGHBOR CELL
    // ============================================================

    data class NeighborData(

        @SerializedName("cell_id")
        val cellId: Int,

        @SerializedName("lac")
        val lac: Int,

        @SerializedName("rssi")
        val rssi: Int,

        @SerializedName("pci")
        val pci: Int = 0,

        @SerializedName("rsrp")
        val rsrp: Int = 0,

        @SerializedName("rsrq")
        val rsrq: Int = 0
    )
}


// ================================================================
// API RESPONSE
// ================================================================

data class ApiResponse(

    @SerializedName("status")
    val status: String,

    @SerializedName("update_id")
    val updateId: Int? = null,

    @SerializedName("trilateration")
    val trilateration: TrilaterationResult? = null,

    @SerializedName("cellular_estimate")
    val cellularEstimate: CellularEstimate? = null
)


// ================================================================
// CELLULAR ESTIMATE
// ================================================================

data class CellularEstimate(

    @SerializedName("latitude")
    val latitude: Double?,

    @SerializedName("longitude")
    val longitude: Double?,

    @SerializedName("accuracy")
    val accuracy: Double?,

    @SerializedName("method")
    val method: String?
)


// ================================================================
// TRILATERATION
// ================================================================

data class TrilaterationResult(

    @SerializedName("lat")
    val lat: Double?,

    @SerializedName("lon")
    val lon: Double?,

    @SerializedName("accuracy")
    val accuracy: Double?
)