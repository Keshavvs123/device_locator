package com.locator.device.api.model

import com.google.gson.annotations.SerializedName

data class CellEstimatePayload(

    @SerializedName("mcc")
    val mcc: Int,

    @SerializedName("mnc")
    val mnc: Int,

    @SerializedName("tac")
    val tac: Int,

    @SerializedName("cell_id")
    val cellId: Int,

    @SerializedName("neighbors")
    val neighbors: List<NeighborEstimate> = emptyList()
)

data class NeighborEstimate(

    @SerializedName("cell_id")
    val cellId: Int,

    @SerializedName("lac")
    val lac: Int,

    @SerializedName("rssi")
    val rssi: Int
)
