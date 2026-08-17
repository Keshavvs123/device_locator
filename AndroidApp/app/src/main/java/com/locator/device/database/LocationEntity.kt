package com.locator.device.database

import androidx.room.ColumnInfo
import androidx.room.Entity
import androidx.room.PrimaryKey

@Entity(tableName = "location_cache")
data class LocationEntity(
    @ColumnInfo(name = "device_id") val deviceId: String,
    @ColumnInfo(name = "timestamp") val timestamp: Long,
    @ColumnInfo(name = "payload_json") val payloadJson: String,
    @ColumnInfo(name = "is_synced") var isSynced: Boolean = false
) {
    @PrimaryKey(autoGenerate = true)
    var id: Int = 0
}
