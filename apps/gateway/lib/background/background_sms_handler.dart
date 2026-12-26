import 'dart:ui';

import 'package:flutter/widgets.dart';
import 'package:telephony/telephony.dart';

import '../services/api_client.dart';
import '../services/inbound_service.dart';
import '../services/notification_service.dart';
import '../services/secure_store.dart';
import '../services/settings_store.dart';

@pragma('vm:entry-point')
Future<void> backgroundMessageHandler(SmsMessage message) async {
  WidgetsFlutterBinding.ensureInitialized();
  DartPluginRegistrant.ensureInitialized();

  final settings = SettingsStore();
  await settings.init();
  final credentials = await SecureStore().load();
  if (credentials == null || !settings.serviceRunning) {
    return;
  }

  final api = ApiClient(
    credentials.serverUrl,
    credentials.deviceToken,
    mode: credentials.mode,
    deviceId: credentials.deviceId,
    headers: credentials.headers,
    capabilities: credentials.capabilities,
    whitelist: credentials.whitelist,
    webhookUrl: credentials.webhookUrl,
    webhookHeaders: credentials.webhookHeaders,
  );
  final notifications = NotificationService();
  try {
    await InboundService.handle(
      message: message,
      api: api,
      settings: settings,
      notifications: notifications,
    );
  } catch (error) {
    await settings.addLog('Background SMS handler failed: $error');
  }
}
