package app.txtflow.gateway

import android.Manifest
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.provider.Settings
import android.telephony.SubscriptionManager
import android.telephony.TelephonyManager
import androidx.annotation.NonNull
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    private val channelName = "app.txtflow.gateway/native"

    override fun configureFlutterEngine(@NonNull flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, channelName).setMethodCallHandler { call, result ->
            when (call.method) {
                "getDeviceInfo" -> result.success(deviceInfo())
                "getSimCards" -> {
                    try {
                        result.success(simCards())
                    } catch (e: SecurityException) {
                        result.error("PERMISSION_DENIED", "Phone permission is required to read SIM cards.", null)
                    } catch (e: Exception) {
                        result.error("UNAVAILABLE", "Could not read SIM cards: ${e.message}", null)
                    }
                }
                "getSystemPhoneNumber" -> {
                    try {
                        result.success(systemPhoneNumber())
                    } catch (e: SecurityException) {
                        result.error("PERMISSION_DENIED", "Phone permission is required to read the number.", null)
                    } catch (e: Exception) {
                        result.success(null)
                    }
                }
                "getDefaultSimSubscriptionId" -> {
                    try {
                        result.success(SubscriptionManager.getDefaultSmsSubscriptionId())
                    } catch (e: Exception) {
                        result.success(-1)
                    }
                }
                "openBatteryOptimizationSettings" -> {
                    try {
                        val intent = Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS)
                        intent.data = Uri.parse("package:$packageName")
                        startActivity(intent)
                    } catch (e: Exception) {
                        startActivity(Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS))
                    }
                    result.success(true)
                }
                "openAppSettings" -> {
                    val intent = Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS)
                    intent.data = Uri.parse("package:$packageName")
                    startActivity(intent)
                    result.success(true)
                }
                else -> result.notImplemented()
            }
        }
    }

    private fun deviceInfo(): Map<String, Any?> {
        val packageInfo = packageManager.getPackageInfo(packageName, 0)
        return mapOf(
            "manufacturer" to Build.MANUFACTURER,
            "brand" to Build.BRAND,
            "model" to Build.MODEL,
            "deviceName" to listOf(Build.MANUFACTURER, Build.MODEL).joinToString(" ").trim(),
            "androidVersion" to Build.VERSION.RELEASE,
            "sdkInt" to Build.VERSION.SDK_INT,
            "appVersion" to packageInfo.versionName,
        )
    }

    private fun simCards(): List<Map<String, Any?>> {
        val subscriptionManager = getSystemService(Context.TELEPHONY_SUBSCRIPTION_SERVICE) as SubscriptionManager
        val subscriptions = subscriptionManager.activeSubscriptionInfoList ?: return emptyList()
        return subscriptions.map { sub ->
            val number = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                try {
                    subscriptionManager.getPhoneNumber(sub.subscriptionId) ?: ""
                } catch (e: SecurityException) {
                    ""
                }
            } else {
                @Suppress("DEPRECATION")
                sub.number ?: ""
            }
            mapOf(
                "subscriptionId" to sub.subscriptionId,
                "slotIndex" to sub.simSlotIndex,
                "carrierName" to (sub.carrierName?.toString() ?: ""),
                "displayName" to (sub.displayName?.toString() ?: ""),
                "phoneNumber" to number,
            )
        }
    }

    private fun systemPhoneNumber(): String? {
        val telephonyManager = getSystemService(Context.TELEPHONY_SERVICE) as TelephonyManager
        val subscriptionManager = getSystemService(Context.TELEPHONY_SUBSCRIPTION_SERVICE) as SubscriptionManager
        val defaultSubId = SubscriptionManager.getDefaultSmsSubscriptionId()
        return if (defaultSubId != SubscriptionManager.INVALID_SUBSCRIPTION_ID && Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            try {
                subscriptionManager.getPhoneNumber(defaultSubId)
            } catch (e: SecurityException) {
                @Suppress("DEPRECATION")
                telephonyManager.line1Number
            }
        } else {
            @Suppress("DEPRECATION")
            telephonyManager.line1Number
        }
    }
}
