package com.locator.device.api.model

import com.google.gson.annotations.SerializedName

data class CellEstimateResponse(

    @SerializedName("latitude")
    val latitude: Double?,

    @SerializedName("longitude")
    val longitude: Double?,

    @SerializedName("accuracy")
    val accuracy: Double?,

    @SerializedName("source")
    val source: String?,

    @SerializedName("method")
    val method: String?,

    @SerializedName("radio")
    val radio: String? = null,

    @SerializedName("samples")
    val samples: Int? = null,

    @SerializedName("message")
    val message: String? = null
)