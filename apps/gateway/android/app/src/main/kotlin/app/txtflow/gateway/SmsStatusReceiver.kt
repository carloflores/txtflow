package app.txtflow.gateway

import android.app.Activity
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.SharedPreferences
import android.telephony.SmsManager
import org.json.JSONArray
import org.json.JSONObject
import java.util.UUID

/**
 * The native sent/delivered receiver writes status events to the same
 * FlutterSharedPreferences store that the Dart outbox drains. No network or
 * device token is needed here; the Dart poll reports updates to the server.
 */
private object SmsStatusStore {
    private const val REQUEST_PREFS = "txtflow_sms_status"
    private const val STATE_PREFIX = "state_"
    private const val FLUTTER_PREFS = "FlutterSharedPreferences"
    private const val OUTBOX_KEY = "flutter.status_outbox"
    private const val MAX_OUTBOX = 200

    private fun requestPrefs(context: Context): SharedPreferences =
        context.getSharedPreferences(REQUEST_PREFS, Context.MODE_PRIVATE)

    private fun flutterPrefs(context: Context): SharedPreferences =
        context.getSharedPreferences(FLUTTER_PREFS, Context.MODE_PRIVATE)

    private fun readArray(raw: String?): JSONArray {
        if (raw.isNullOrBlank()) return JSONArray()
        return try {
            JSONArray(raw)
        } catch (_: Exception) {
            JSONArray()
        }
    }

    private fun readObject(raw: String?): JSONObject {
        if (raw.isNullOrBlank()) return JSONObject()
        return try {
            JSONObject(raw)
        } catch (_: Exception) {
            JSONObject()
        }
    }

    fun appendUpdate(
        context: Context,
        messageId: String,
        status: String,
        address: String?,
        failureCode: String?,
        errorMessage: String?,
    ) {
        synchronized(this) {
            val preferences = flutterPrefs(context)
            val queue = readArray(preferences.getString(OUTBOX_KEY, null))
            queue.put(
                JSONObject().apply {
                    put("id", UUID.randomUUID().toString())
                    put("messageId", messageId)
                    put("status", status)
                    put("address", address)
                    put("failureCode", failureCode)
                    put("errorMessage", errorMessage)
                    put("createdAt", System.currentTimeMillis())
                }
            )
            while (queue.length() > MAX_OUTBOX) {
                queue.remove(0)
            }
            preferences.edit().putString(OUTBOX_KEY, queue.toString()).commit()
        }
    }

    fun readState(context: Context, requestKey: String): JSONObject =
        readObject(requestPrefs(context).getString(STATE_PREFIX + requestKey, null))

    fun writeState(context: Context, requestKey: String, state: JSONObject) {
        requestPrefs(context).edit().putString(STATE_PREFIX + requestKey, state.toString()).apply()
    }

    fun clearState(context: Context, requestKey: String) {
        requestPrefs(context).edit().remove(STATE_PREFIX + requestKey).apply()
    }
}

class SmsStatusReceiver : BroadcastReceiver() {
    companion object {
        const val ACTION_SMS_SENT = "app.txtflow.gateway.SMS_SENT_STATUS"
        const val ACTION_SMS_DELIVERED = "app.txtflow.gateway.SMS_DELIVERED_STATUS"

        const val EXTRA_REQUEST_KEY = "requestKey"
        const val EXTRA_MESSAGE_ID = "messageId"
        const val EXTRA_ADDRESS = "address"
        const val EXTRA_PART_COUNT = "partCount"
    }

    override fun onReceive(context: Context?, intent: Intent?) {
        if (context == null || intent == null) return
        val action = intent.action ?: return
        val requestKey = intent.getStringExtra(EXTRA_REQUEST_KEY) ?: return
        val messageId = intent.getStringExtra(EXTRA_MESSAGE_ID) ?: return
        val address = intent.getStringExtra(EXTRA_ADDRESS)
        val partCount = intent.getIntExtra(EXTRA_PART_COUNT, 1).coerceAtLeast(1)
        val state = SmsStatusStore.readState(context, requestKey)

        when (action) {
            ACTION_SMS_SENT -> handleSent(context, requestKey, state, partCount, messageId, address)
            ACTION_SMS_DELIVERED -> handleDelivered(context, requestKey, state, partCount, messageId, address)
        }
    }

    private fun handleSent(
        context: Context,
        requestKey: String,
        state: JSONObject,
        partCount: Int,
        messageId: String,
        address: String?,
    ) {
        if (state.optBoolean("terminal", false)) return

        if (resultCode != Activity.RESULT_OK) {
            val (failureCode, errorMessage) = mapSendFailure(resultCode)
            state.put("terminal", true)
            SmsStatusStore.writeState(context, requestKey, state)
            SmsStatusStore.appendUpdate(context, messageId, "failed", address, failureCode, errorMessage)
            SmsStatusStore.clearState(context, requestKey)
            return
        }

        val sentCount = state.optInt("sentCount", 0) + 1
        state.put("sentCount", sentCount)
        if (sentCount >= partCount && !state.optBoolean("sentRecorded", false)) {
            state.put("sentRecorded", true)
            SmsStatusStore.appendUpdate(context, messageId, "sent", address, null, null)
        }
        SmsStatusStore.writeState(context, requestKey, state)
    }

    private fun handleDelivered(
        context: Context,
        requestKey: String,
        state: JSONObject,
        partCount: Int,
        messageId: String,
        address: String?,
    ) {
        if (state.optBoolean("terminal", false)) return

        if (resultCode != Activity.RESULT_OK) {
            state.put("terminal", true)
            SmsStatusStore.writeState(context, requestKey, state)
            SmsStatusStore.appendUpdate(
                context,
                messageId,
                "failed",
                address,
                "delivery_failed",
                "The carrier did not confirm delivery.",
            )
            SmsStatusStore.clearState(context, requestKey)
            return
        }

        val deliveredCount = state.optInt("deliveredCount", 0) + 1
        state.put("deliveredCount", deliveredCount)
        if (deliveredCount >= partCount && !state.optBoolean("deliveredRecorded", false)) {
            state.put("deliveredRecorded", true)
            state.put("terminal", true)
            SmsStatusStore.appendUpdate(context, messageId, "delivered", address, null, null)
            SmsStatusStore.clearState(context, requestKey)
            return
        }
        SmsStatusStore.writeState(context, requestKey, state)
    }

    private fun mapSendFailure(code: Int): Pair<String, String> = when (code) {
        SmsManager.RESULT_ERROR_GENERIC_FAILURE -> "generic_failure" to "Generic failure"
        SmsManager.RESULT_ERROR_NO_SERVICE -> "no_service" to "No service"
        SmsManager.RESULT_ERROR_NULL_PDU -> "null_pdu" to "Invalid PDU"
        SmsManager.RESULT_ERROR_RADIO_OFF -> "radio_off" to "Radio off"
        else -> "send_error" to "Send failed"
    }
}
