package com.locator.device.api.model

import com.google.gson.annotations.SerializedName

data class RecoveryRequest(

    @SerializedName("phone_number")
    val phoneNumber: String,

    @SerializedName("recovery_code")
    val recoveryCode: String
)

data class RecoveryLocationResponse(

    @SerializedName("status")
    val status: String,

    @SerializedName("device_id")
    val deviceId: String?,

    @SerializedName("device_name")
    val deviceName: String?,

    @SerializedName("phone_number")
    val phoneNumber: String?,

    @SerializedName("location_available")
    val locationAvailable: Boolean,

    @SerializedName("latitude")
    val latitude: Double?,

    @SerializedName("longitude")
    val longitude: Double?,

    @SerializedName("accuracy")
    val accuracy: Double?,

    @SerializedName("source")
    val source: String?,

    @SerializedName("confidence")
    val confidence: Double?,

    @SerializedName("timestamp")
    val timestamp: Long?,

    @SerializedName("message")
    val message: String?
)