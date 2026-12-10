import 'package:telephony/telephony.dart';

import 'api_client.dart';
import 'notification_service.dart';
import 'settings_store.dart';

class InboundService {
  static Future<void> handle({
    required SmsMessage message,
    required ApiClient api,
    required SettingsStore settings,
    required NotificationService notifications,
  }) async {
    final address = message.address?.trim() ?? '';
    final body = message.body?.trim() ?? '';
    if (address.isEmpty || body.isEmpty) return;

    final timestamp = message.date ?? DateTime.now().millisecondsSinceEpoch;
    final externalId = '${address}_${timestamp}_${_stableHash(body)}';
    if (await settings.isMessageProcessed(externalId)) {
      return;
    }
    await settings.markMessageProcessed(externalId);

    if (settings.notificationsEnabled) {
      try {
        await notifications.showIncomingSms(address: address, body: body);
      } catch (error) {
        await settings.addLog('Notification failed: $error');
      }
    }

    try {
      await api.postInbound(
        address: address,
        body: body,
        timestamp: timestamp,
        externalId: externalId,
      );
      await settings.addLog('Inbound SMS from $address forwarded.');
    } on ApiException catch (error) {
      if (error.isUnauthorized) {
        await settings.addLog('Inbound SMS kept: device token rejected.');
      } else {
        await settings.addLog('Inbound SMS queued: ${error.message}');
      }
      await settings.enqueueInbound({
        'id': externalId,
        'address': address,
        'body': body,
        'timestamp': timestamp,
        'externalId': externalId,
      });
    } catch (error) {
      await settings.addLog('Inbound SMS queued: $error');
      await settings.enqueueInbound({
        'id': externalId,
        'address': address,
        'body': body,
        'timestamp': timestamp,
        'externalId': externalId,
      });
    }
  }

  static int _stableHash(String value) {
    var hash = 17;
    for (final rune in value.runes) {
      hash = (hash * 31 + rune) & 0x7fffffff;
    }
    return hash;
  }
}
