package com.locator.device.service

import android.content.Context
import android.util.Log
import androidx.work.Worker
import androidx.work.WorkerParameters
import com.google.gson.Gson
import com.locator.device.api.ApiClient
import com.locator.device.api.model.LocationPayload
import com.locator.device.database.AppDatabase
import java.io.IOException

class SyncWorker(context: Context, workerParams: WorkerParameters) : Worker(context, workerParams) {
    companion object {
        private const val TAG = "SyncWorker"
    }

    private val gson = Gson()
    private val locationDao = AppDatabase.getInstance(context).locationDao()

    override fun doWork(): Result {
        Log.d(TAG, "SyncWorker triggered. Checking database for unsynced logs.")
        val unsynced = locationDao.getUnsynced()

        if (unsynced.isEmpty()) {
            Log.d(TAG, "No unsynced locations found in cache.")
            return Result.success()
        }

        Log.d(TAG, "Found ${unsynced.size} unsynced logs. Starting batch upload.")
        var hasFailures = false

        for (entity in unsynced) {
            try {
                // Deserialize payload and mark as cached sync
                val payload = gson.fromJson(entity.payloadJson, LocationPayload::class.java)
                payload.isOnline = false // Synced offline cache indicator

                val apiService = ApiClient.getService(applicationContext)
                if (apiService == null) {
                    hasFailures = true
                    continue
                }
                val response = apiService.postLocation(payload).execute()

                if (response.isSuccessful && response.body() != null) {
                    locationDao.markSynced(entity.id)
                    Log.d(TAG, "Synced cached location ID ${entity.id} successfully.")
                } else {
                    Log.w(TAG, "Server rejected cached location ID: ${entity.id}, Response Code: ${response.code()}")
                    hasFailures = true
                }
            } catch (e: IOException) {
                Log.e(TAG, "Network failure syncing cached location ID ${entity.id}: ${e.message}")
                return Result.retry() // Retry work later when internet is available again
            } catch (e: Exception) {
                Log.e(TAG, "Unexpected error processing cached location ID ${entity.id}: ${e.message}")
                hasFailures = true
            }
        }

        // Clean up database cache to prevent storage bloat
        locationDao.deleteSynced()

        return if (hasFailures) {
            Result.failure()
        } else {
            Log.d(TAG, "SyncWorker finished processing all cached entries.")
            Result.success()
        }
    }
}
