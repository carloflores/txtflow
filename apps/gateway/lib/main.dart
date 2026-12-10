import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:workmanager/workmanager.dart';

import 'app.dart';
import 'background/background_task.dart';
import 'providers/gateway_provider.dart';
import 'services/device_info_service.dart';
import 'services/notification_service.dart';
import 'services/secure_store.dart';
import 'services/settings_store.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  try {
    await Workmanager().initialize(callbackDispatcher);
  } catch (_) {
    // The foreground service still works if Workmanager is unavailable.
  }

  final settings = SettingsStore();
  final notifications = NotificationService();
  await notifications.init();

  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider(
          create: (_) => GatewayProvider(
            settings: settings,
            secureStore: SecureStore(),
            deviceInfo: DeviceInfoService(),
            notifications: notifications,
          )..init(),
        ),
      ],
      child: const TxtFlowApp(),
    ),
  );
}
