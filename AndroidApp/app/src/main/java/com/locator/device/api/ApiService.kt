package com.locator.device.api

import com.locator.device.api.model.ApiResponse
import com.locator.device.api.model.LocationPayload
import com.locator.device.api.model.RecoveryLocationResponse
import com.locator.device.api.model.RecoveryRequest

import retrofit2.Call
import retrofit2.http.Body
import retrofit2.http.POST

interface ApiService {

    @POST("api/location")
    fun postLocation(
        @Body payload: LocationPayload
    ): Call<ApiResponse>

    @POST("api/recovery/locate")
    fun locateByRecoveryCode(
        @Body request: RecoveryRequest
    ): Call<RecoveryLocationResponse>
}