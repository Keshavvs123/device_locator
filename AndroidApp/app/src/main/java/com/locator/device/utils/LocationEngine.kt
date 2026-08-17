package com.locator.device.utils

import android.location.Location

data class LocationResult(
    val source: String,
    val latitude: Double,
    val longitude: Double,
    val accuracy: Double,
    val timestamp: Long,
    val confidence: Double
)

object LocationEngine {
    fun determineSource(location: Location): String {
        return if (location.provider == "gps" || location.accuracy <= 25.0) {
            "GPS"
        } else {
            "NETWORK"
        }
    }

    fun calculateConfidence(source: String, accuracy: Float): Double {
        return when (source) {
            "GPS" -> {
                if (accuracy <= 10f) 0.99 else if (accuracy <= 30f) 0.95 else 0.90
            }
            "NETWORK" -> {
                if (accuracy <= 50f) 0.85 else if (accuracy <= 150f) 0.80 else 0.70
            }
            "CELL_TOWER" -> 0.50
            else -> 0.30
        }
    }
}
