import 'package:flutter_local_notifications/flutter_local_notifications.dart';

class NotificationService {
  final FlutterLocalNotificationsPlugin _plugin =
      FlutterLocalNotificationsPlugin();
  bool _initialized = false;

  Future<void> init() async {
    if (_initialized) return;
    const androidSettings = AndroidInitializationSettings(
      '@mipmap/ic_launcher',
    );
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
        .resolvePlatformSpecificImplementation<
          AndroidFlutterLocalNotificationsPlugin
        >()
        ?.createNotificationChannel(incomingChannel);

    _initialized = true;
  }

  Future<void> showIncomingSms({required String address}) async {
    await init();
    // Do not put SMS contents on the lock screen or notification shade.
    // The dashboard is the source of truth for message bodies.
    const details = NotificationDetails(
      android: AndroidNotificationDetails(
        'txtflow_incoming',
        'Incoming SMS',
        channelDescription:
            'Alerts for messages received by the TxtFlow gateway',
        importance: Importance.high,
        priority: Priority.high,
        category: AndroidNotificationCategory.message,
        visibility: NotificationVisibility.private,
      ),
    );
    await _plugin.show(
      address.hashCode,
      'New SMS received',
      'Open TxtFlow to review the message.',
      details,
      payload: address,
    );
  }
}
