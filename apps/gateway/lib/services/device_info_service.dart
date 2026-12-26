import 'package:flutter/services.dart';

import '../core/constants.dart';
import '../models/sim_card.dart';

class DeviceInfoService {
  static const _channel = MethodChannel(AppConstants.channelNative);

  Map<String, dynamic> _deviceInfo = {};
  List<SimCard> _sims = const [];

  Map<String, dynamic> get deviceInfo => Map.unmodifiable(_deviceInfo);
  List<SimCard> get sims => List.unmodifiable(_sims);

  String get appVersion => _deviceInfo['appVersion']?.toString() ?? '1.0.0';

  String get deviceName {
    final model = _deviceInfo['model']?.toString() ?? '';
    final manufacturer = _deviceInfo['manufacturer']?.toString() ?? '';
    if (model.isEmpty) return 'Android gateway';
    if (manufacturer.isEmpty) return model;
    return '$manufacturer $model';
  }

  Future<void> load() async {
    try {
      final raw = await _channel.invokeMethod<dynamic>('getDeviceInfo');
      if (raw is Map) {
        _deviceInfo = Map<String, dynamic>.from(raw);
      }
    } on MissingPluginException {
      _deviceInfo = {};
    } on PlatformException {
      _deviceInfo = {};
    }
  }

  Future<List<SimCard>> refreshSims() async {
    try {
      final raw = await _channel.invokeMethod<dynamic>('getSimCards');
      if (raw is List) {
        _sims = raw
            .whereType<Map>()
            .map((item) => SimCard.fromMap(item))
            .where((sim) => sim.subscriptionId >= 0)
            .toList();
      } else {
        _sims = const [];
      }
    } on MissingPluginException {
      _sims = const [];
    } on PlatformException {
      _sims = const [];
    }
    return _sims;
  }

  Future<String?> getSystemPhoneNumber() async {
    try {
      final raw = await _channel.invokeMethod<dynamic>('getSystemPhoneNumber');
      final value = raw?.toString().trim() ?? '';
      return value.isEmpty ? null : value;
    } on PlatformException {
      return null;
    } on MissingPluginException {
      return null;
    }
  }

  Future<int> getDefaultSimSubscriptionId() async {
    try {
      final raw = await _channel.invokeMethod<dynamic>(
        'getDefaultSimSubscriptionId',
      );
      return (raw as num?)?.toInt() ?? -1;
    } on PlatformException {
      return -1;
    } on MissingPluginException {
      return -1;
    }
  }

  Future<void> openBatteryOptimizationSettings() async {
    try {
      await _channel.invokeMethod<void>('openBatteryOptimizationSettings');
    } on PlatformException {
      await openAppSettings();
    }
  }

  Future<void> openAppSettings() async {
    try {
      await _channel.invokeMethod<void>('openAppSettings');
    } on PlatformException {
      // The user can open Settings manually.
    }
  }
}
