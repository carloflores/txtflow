import '../models/device_config.dart';
import 'api_client.dart';
import 'settings_store.dart';

class OutboxService {
  static bool _statusDraining = false;
  static bool _inboundDraining = false;

  static Future<int> drainStatuses({
    required ApiClient api,
    required SettingsStore settings,
  }) async {
    if (_statusDraining) return 0;
    _statusDraining = true;
    try {
      final items = await settings.readStatusOutbox();
      if (items.isEmpty) return 0;

      final processed = <String>{};
      for (final item in items) {
        final id = item['id']?.toString() ?? '';
        final messageId = item['messageId']?.toString() ?? '';
        final status = item['status']?.toString() ?? '';
        if (id.isEmpty || messageId.isEmpty || status.isEmpty) {
          if (id.isNotEmpty) processed.add(id);
          continue;
        }
        try {
          await api.reportStatus(
            messageId,
            status: status,
            failureCode: item['failureCode']?.toString(),
            errorMessage: item['errorMessage']?.toString(),
          );
          await api.sendWebhookEvent(
            eventType: 'message.$status',
            description: 'Message $messageId reported $status',
            message: {
              'id': messageId,
              'status': status,
              if (item['errorMessage'] != null)
                'errorMessage': item['errorMessage'].toString(),
            },
            metadata: {'messageId': messageId, 'status': status},
          );
          processed.add(id);
        } on ApiException catch (error) {
          if (error.isUnauthorized) break;
          if (error.statusCode == 400 ||
              error.statusCode == 404 ||
              error.statusCode == 409) {
            processed.add(id);
            await settings.addLog(
              'Status update dropped for $messageId (${error.statusCode}).',
            );
          } else {
            break;
          }
        } catch (_) {
          break;
        }
      }

      if (processed.isEmpty) return 0;
      final current = await settings.readStatusOutbox();
      final remaining = current
          .where((item) => !processed.contains(item['id']?.toString() ?? ''))
          .toList();
      await settings.writeStatusOutbox(remaining);
      if (processed.isNotEmpty) {
        await settings.addLog(
          'Reported ${processed.length} delivery update(s).',
        );
      }
      return processed.length;
    } finally {
      _statusDraining = false;
    }
  }

  static Future<int> drainInbound({
    required ApiClient api,
    required SettingsStore settings,
  }) async {
    if (_inboundDraining) return 0;
    _inboundDraining = true;
    try {
      final items = await settings.readInboundOutbox();
      if (items.isEmpty) return 0;

      final processed = <String>{};
      for (var index = 0; index < items.length; index++) {
        final item = items[index];
        final key = item['id']?.toString() ?? 'inbound-$index';
        final address = item['address']?.toString() ?? '';
        final body = item['body']?.toString() ?? '';
        final timestamp =
            (item['timestamp'] as num?)?.toInt() ??
            DateTime.now().millisecondsSinceEpoch;
        final externalId = item['externalId']?.toString() ?? '';
        if (address.isEmpty || body.isEmpty || externalId.isEmpty) {
          processed.add(key);
          continue;
        }
        try {
          await api.postInbound(
            address: address,
            body: body,
            timestamp: timestamp,
            externalId: externalId,
          );
          processed.add(key);
        } on ApiException catch (error) {
          if (error.isUnauthorized) break;
          if (error.statusCode == 400 ||
              error.statusCode == 404 ||
              error.statusCode == 409) {
            processed.add(key);
            await settings.addLog(
              'Inbound message dropped (${error.statusCode}).',
            );
          } else {
            break;
          }
        } catch (_) {
          break;
        }
      }

      if (processed.isEmpty) return 0;
      final current = await settings.readInboundOutbox();
      final remaining = current
          .where((item) => !processed.contains(item['id']?.toString() ?? ''))
          .toList();
      await settings.writeInboundOutbox(remaining);
      if (processed.isNotEmpty) {
        await settings.addLog('Synced ${processed.length} inbound message(s).');
      }
      return processed.length;
    } finally {
      _inboundDraining = false;
    }
  }

  static Future<void> enqueueSendFailure({
    required SettingsStore settings,
    required DeviceMessage message,
  }) async {
    await settings.enqueueStatus({
      'id': '${DateTime.now().microsecondsSinceEpoch}-${message.id}',
      'messageId': message.id,
      'status': 'failed',
      'failureCode': 'send_error',
      'errorMessage': 'The gateway could not hand the message to Android.',
      'createdAt': DateTime.now().millisecondsSinceEpoch,
    });
  }
}
