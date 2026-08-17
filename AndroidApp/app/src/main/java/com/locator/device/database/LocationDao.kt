package com.locator.device.database

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.Query

@Dao
interface LocationDao {
    @Insert
    fun insert(entity: LocationEntity)

    @Query("SELECT * FROM location_cache WHERE is_synced = 0 ORDER BY timestamp ASC")
    fun getUnsynced(): List<LocationEntity>

    @Query("UPDATE location_cache SET is_synced = 1 WHERE id = :id")
    fun markSynced(id: Int)

    @Query("DELETE FROM location_cache WHERE is_synced = 1")
    fun deleteSynced()

    @Query("SELECT COUNT(*) FROM location_cache WHERE is_synced = 0")
    fun getUnsyncedCount(): Int
}
