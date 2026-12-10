import 'package:flutter_local_notifications/flutter_local_notifications.dart';

class NotificationService {
  final FlutterLocalNotificationsPlugin _plugin = FlutterLocalNotificationsPlugin();
  bool _initialized = false;

  Future<void> init() async {
    if (_initialized) return;
    const androidSettings = AndroidInitializationSettings('@mipmap/ic_launcher');
    const settings = InitializationSettings(android: androidSettings);
    await _plugin.initialize(settings);

    const incomingChannel = AndroidNotificationChannel(
      'txtflow_incoming',
      'Incoming SMS',
      description: 'Alerts for messages received by the TxtFlow gateway',
      importance: Importance.high,
      playSound: true,
      enableVibration: true,
    );
    await _plugin
        .resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>()
        ?.createNotificationChannel(incomingChannel);

    _initialized = true;
  }

  Future<void> showIncomingSms({required String address, required String body}) async {
    await init();
    final preview = body.length > 140 ? '${body.substring(0, 140)}…' : body;
    const details = NotificationDetails(
      android: AndroidNotificationDetails(
        'txtflow_incoming',
        'Incoming SMS',
        channelDescription: 'Alerts for messages received by the TxtFlow gateway',
        importance: Importance.high,
        priority: Priority.high,
        category: AndroidNotificationCategory.message,
      ),
    );
    await _plugin.show(address.hashCode, address, preview, details, payload: address);
  }
}
