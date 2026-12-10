package app.txtflow.gateway

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.provider.Telephony
import com.shounakmulay.telephony.sms.IncomingSmsReceiver

/**
 * Receives SMS_RECEIVED and forwards it to the telephony plugin.
 * TxtFlow is not the default SMS app and does not read the system inbox.
 */
class SmsReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        if (intent?.action == Telephony.Sms.Intents.SMS_RECEIVED_ACTION) {
            IncomingSmsReceiver().onReceive(context, intent)
        }
    }
}
