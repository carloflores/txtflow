import 'dart:ui';

import 'package:flutter/widgets.dart';
import 'package:workmanager/workmanager.dart';

import '../services/device_info_service.dart';
import '../services/gateway_service.dart';
import '../services/notification_service.dart';
import '../services/secure_store.dart';
import '../services/settings_store.dart';

@pragma('vm:entry-point')
void callbackDispatcher() {
  WidgetsFlutterBinding.ensureInitialized();
  DartPluginRegistrant.ensureInitialized();

  Workmanager().executeTask((task, inputData) async {
    final settings = SettingsStore();
    await settings.init();
    final secure = SecureStore();
    final credentials = await secure.load();
    if (credentials == null) {
      return true;
    }
    if (!settings.serviceRunning) {
      return true;
    }

    final service = GatewayService(
      serverUrl: credentials.serverUrl,
      deviceToken: credentials.deviceToken,
      settings: settings,
      deviceInfo: DeviceInfoService(),
      notifications: NotificationService(),
      mode: credentials.mode,
      deviceId: credentials.deviceId,
      headers: credentials.headers,
      capabilities: credentials.capabilities,
      whitelist: credentials.whitelist,
      webhookUrl: credentials.webhookUrl,
      webhookHeaders: credentials.webhookHeaders,
    );
    final result = await service.poll(isBackground: true);
    return result.status != GatewayPollStatus.offline;
  });
}
