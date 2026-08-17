package com.locator.device.utils

import android.annotation.SuppressLint
import android.content.Context
import android.os.Build
import android.telephony.CellIdentityNr
import android.telephony.CellInfo
import android.telephony.CellInfoGsm
import android.telephony.CellInfoLte
import android.telephony.CellInfoNr
import android.telephony.CellInfoWcdma
import android.telephony.CellSignalStrengthNr
import android.telephony.TelephonyManager
import android.util.Log

import com.locator.device.api.model.LocationPayload

object CellInfoHelper {

    private const val TAG = "CellInfoHelper"


    // ============================================================
    // GET ALL CELL INFORMATION
    // ============================================================

    @SuppressLint("MissingPermission")
    fun getCellInfoList(
        context: Context
    ): List<CellInfo> {

        return try {

            val tm =
                context.getSystemService(
                    Context.TELEPHONY_SERVICE
                ) as TelephonyManager

            tm.allCellInfo ?: emptyList()

        } catch (e: Exception) {

            Log.e(
                TAG,
                "Unable to read cell information",
                e
            )

            emptyList()
        }
    }


    // ============================================================
    // SERVING CELL
    // ============================================================

    fun getServingCell(
        context: Context,
        batteryLevel: Int
    ): LocationPayload.NetworkData {

        val cellInfos =
            getCellInfoList(context)

        if (cellInfos.isEmpty()) {

            return LocationPayload.NetworkData(

                type = "UNKNOWN",

                battery = batteryLevel,

                cellId = 0,

                lac = 0,

                mcc = 0,

                mnc = 0,

                rssi = -100,

                pci = 0,

                rsrp = 0,

                rsrq = 0
            )
        }


        // Prefer registered/serving cell

        for (info in cellInfos) {

            if (info.isRegistered) {

                return parseCellInfo(
                    info,
                    batteryLevel
                )
            }
        }


        // Fallback

        return parseCellInfo(
            cellInfos[0],
            batteryLevel
        )
    }


    // ============================================================
    // NEIGHBOR CELLS
    // ============================================================

    fun getNeighboringCells(
        context: Context
    ): List<LocationPayload.NeighborData> {

        val result =
            mutableListOf<LocationPayload.NeighborData>()

        val cellInfos =
            getCellInfoList(context)


        if (cellInfos.isEmpty()) {
            return result
        }


        for (info in cellInfos) {

            // Do not add serving cell as neighbor

            if (info.isRegistered) {
                continue
            }


            val data =
                parseCellInfo(
                    info,
                    100
                )


            if (
                data.cellId == 0 ||
                data.cellId == Int.MAX_VALUE
            ) {
                continue
            }


            result.add(

                LocationPayload.NeighborData(

                    cellId =
                        data.cellId,

                    lac =
                        data.lac,

                    rssi =
                        data.rssi,

                    pci =
                        data.pci,

                    rsrp =
                        data.rsrp,

                    rsrq =
                        data.rsrq
                )
            )
        }


        Log.d(
            TAG,
            "Neighbor cells found: ${result.size}"
        )


        return result
    }


    // ============================================================
    // PARSE CELL
    // ============================================================

    private fun parseCellInfo(
        info: CellInfo,
        batteryLevel: Int
    ): LocationPayload.NetworkData {

        var type = "UNKNOWN"

        var cellId = 0
        var lac = 0

        var mcc = 0
        var mnc = 0

        var rssi = -100

        var pci = 0
        var rsrp = 0
        var rsrq = 0


        try {

            when (info) {

                // =================================================
                // GSM / 2G
                // =================================================

                is CellInfoGsm -> {

                    type = "2G (GSM)"

                    cellId =
                        info.cellIdentity.cid

                    lac =
                        info.cellIdentity.lac

                    mcc =
                        parseIntSafely(
                            info.cellIdentity.mccString
                        )

                    mnc =
                        parseIntSafely(
                            info.cellIdentity.mncString
                        )

                    rssi =
                        info.cellSignalStrength.dbm
                }


                // =================================================
                // WCDMA / 3G
                // =================================================

                is CellInfoWcdma -> {

                    type = "3G (WCDMA)"

                    cellId =
                        info.cellIdentity.cid

                    lac =
                        info.cellIdentity.lac

                    mcc =
                        parseIntSafely(
                            info.cellIdentity.mccString
                        )

                    mnc =
                        parseIntSafely(
                            info.cellIdentity.mncString
                        )

                    rssi =
                        info.cellSignalStrength.dbm
                }


                // =================================================
                // LTE / 4G
                // =================================================

                is CellInfoLte -> {

                    type = "4G (LTE)"

                    cellId =
                        info.cellIdentity.ci

                    lac =
                        info.cellIdentity.tac

                    mcc =
                        parseIntSafely(
                            info.cellIdentity.mccString
                        )

                    mnc =
                        parseIntSafely(
                            info.cellIdentity.mncString
                        )

                    pci =
                        info.cellIdentity.pci

                    rssi =
                        info.cellSignalStrength.dbm

                    rsrp =
                        info.cellSignalStrength.rsrp

                    rsrq =
                        info.cellSignalStrength.rsrq
                }


                // =================================================
                // NR / 5G
                // =================================================

                is CellInfoNr -> {

                    type = "5G (NR)"

                    if (
                        Build.VERSION.SDK_INT >=
                        Build.VERSION_CODES.Q
                    ) {

                        val identity =
                            info.cellIdentity as CellIdentityNr


                        val nci =
                            identity.nci


                        cellId =
                            if (
                                nci <= Int.MAX_VALUE
                            ) {

                                nci.toInt()

                            } else {

                                0
                            }


                        lac =
                            identity.tac

                        mcc =
                            parseIntSafely(
                                identity.mccString
                            )

                        mnc =
                            parseIntSafely(
                                identity.mncString
                            )

                        pci =
                            identity.pci

                        val nrStrength = info.cellSignalStrength as CellSignalStrengthNr
                        rssi = nrStrength.dbm
                        rsrp = nrStrength.ssRsrp
                        rsrq = nrStrength.ssRsrq
                    }
                }
            }

        } catch (e: Exception) {

            Log.e(
                TAG,
                "Failed parsing cell information",
                e
            )
        }


        // ============================================================
        // CLEAN INVALID VALUES
        // ============================================================

        if (cellId == Int.MAX_VALUE) {
            cellId = 0
        }

        if (lac == Int.MAX_VALUE) {
            lac = 0
        }

        if (mcc == Int.MAX_VALUE) {
            mcc = 0
        }

        if (mnc == Int.MAX_VALUE) {
            mnc = 0
        }

        if (pci == Int.MAX_VALUE) {
            pci = 0
        }


        if (
            rssi == Int.MAX_VALUE ||
            rssi > 0
        ) {

            rssi = -100
        }


        if (rsrp == Int.MAX_VALUE) {
            rsrp = 0
        }

        if (rsrq == Int.MAX_VALUE) {
            rsrq = 0
        }


        val result =
            LocationPayload.NetworkData(

                type = type,

                battery = batteryLevel,

                cellId = cellId,

                lac = lac,

                mcc = mcc,

                mnc = mnc,

                rssi = rssi,

                pci = pci,

                rsrp = rsrp,

                rsrq = rsrq
            )


        Log.d(
            TAG,
            "CELL: " +
                    "type=${result.type}, " +
                    "MCC=${result.mcc}, " +
                    "MNC=${result.mnc}, " +
                    "TAC=${result.lac}, " +
                    "CellID=${result.cellId}, " +
                    "PCI=${result.pci}, " +
                    "RSRP=${result.rsrp}, " +
                    "RSRQ=${result.rsrq}, " +
                    "RSSI=${result.rssi}"
        )


        return result
    }


    // ============================================================
    // SAFE INTEGER PARSER
    // ============================================================

    private fun parseIntSafely(
        value: String?
    ): Int {

        if (value.isNullOrEmpty()) {
            return 0
        }


        return try {

            value.toInt()

        } catch (
            e: NumberFormatException
        ) {

            0
        }
    }
}