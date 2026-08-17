package com.locator.device.api

import android.content.Context
import okhttp3.OkHttpClient
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import java.util.concurrent.TimeUnit

object ApiClient {

    private const val DEFAULT_BASE_URL =
        "https://alexandria-article-hugh-allan.trycloudflare.com/"

    private var currentBaseUrl: String? = null
    private var service: ApiService? = null

    @JvmStatic
    @Synchronized
    fun getService(context: Context): ApiService? {

        if (currentBaseUrl == null) {

            val prefs =
                context.getSharedPreferences(
                    "api_prefs",
                    Context.MODE_PRIVATE
                )

            currentBaseUrl =
                prefs.getString(
                    "server_url",
                    DEFAULT_BASE_URL
                )
        }

        val url =
            currentBaseUrl

        if (
            url == null ||
            url.trim().isEmpty() ||
            url == "http://" ||
            url == "https://"
        ) {
            return null
        }

        if (service == null) {

            val client =
                OkHttpClient.Builder()
                    .connectTimeout(
                        10,
                        TimeUnit.SECONDS
                    )
                    .readTimeout(
                        15,
                        TimeUnit.SECONDS
                    )
                    .writeTimeout(
                        15,
                        TimeUnit.SECONDS
                    )
                    .build()

            try {

                val retrofit =
                    Retrofit.Builder()
                        .baseUrl(url)
                        .client(client)
                        .addConverterFactory(
                            GsonConverterFactory.create()
                        )
                        .build()

                service =
                    retrofit.create(
                        ApiService::class.java
                    )

            } catch (e: Exception) {

                e.printStackTrace()

                return null
            }
        }

        return service
    }

    @JvmStatic
    @Synchronized
    fun updateBaseUrl(
        context: Context,
        newUrl: String
    ) {

        var formattedUrl =
            newUrl.trim()

        if (
            formattedUrl.isNotEmpty() &&
            !formattedUrl.endsWith("/")
        ) {
            formattedUrl += "/"
        }

        currentBaseUrl =
            formattedUrl

        val prefs =
            context.getSharedPreferences(
                "api_prefs",
                Context.MODE_PRIVATE
            )

        prefs.edit()
            .putString(
                "server_url",
                currentBaseUrl
            )
            .apply()

        service = null
    }

    @JvmStatic
    fun getBaseUrl(
        context: Context
    ): String {

        if (currentBaseUrl == null) {

            val prefs =
                context.getSharedPreferences(
                    "api_prefs",
                    Context.MODE_PRIVATE
                )

            currentBaseUrl =
                prefs.getString(
                    "server_url",
                    DEFAULT_BASE_URL
                )
        }

        return currentBaseUrl
            ?: DEFAULT_BASE_URL
    }
}