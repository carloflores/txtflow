import 'dart:convert';
import 'dart:math';

import 'package:shared_preferences/shared_preferences.dart';

import '../core/constants.dart';
import '../models/device_config.dart';

class SettingsStore {
  late SharedPreferences _prefs;

  Future<void> init() async {
    _prefs = await SharedPreferences.getInstance();
  }

  Future<void> reload() async {
    await _prefs.reload();
  }

  bool get serviceRunning =>
      _prefs.getBool(AppConstants.prefServiceRunning) ?? false;

  Future<void> setServiceRunning(bool value) async {
    await _prefs.setBool(AppConstants.prefServiceRunning, value);
  }

  int get pollingIntervalMinutes =>
      _prefs.getInt(AppConstants.prefPollingInterval) ??
      AppConstants.minimumBackgroundMinutes;

  int? get preferredSimSubscriptionId =>
      _prefs.getInt(AppConstants.prefPreferredSim);

  int? get selectedSimSubscriptionId =>
      _prefs.getInt(AppConstants.prefSelectedSim);

  Future<void> setSelectedSimSubscriptionId(int? value) async {
    if (value == null || value < 0) {
      await _prefs.remove(AppConstants.prefSelectedSim);
    } else {
      await _prefs.setInt(AppConstants.prefSelectedSim, value);
    }
  }

  int get configVersion => _prefs.getInt(AppConstants.prefConfigVersion) ?? 0;

  int get lastPollAt => _prefs.getInt(AppConstants.prefLastPollAt) ?? 0;

  Future<void> setLastPollAt(int value) async {
    await _prefs.setInt(AppConstants.prefLastPollAt, value);
  }

  String get lastServerUrl =>
      _prefs.getString(AppConstants.prefLastServerUrl) ?? '';

  Future<void> setLastServerUrl(String value) async {
    await _prefs.setString(AppConstants.prefLastServerUrl, value);
  }

  bool get notificationsEnabled =>
      _prefs.getBool(AppConstants.prefNotifications) ?? true;

  Future<void> setNotificationsEnabled(bool value) async {
    await _prefs.setBool(AppConstants.prefNotifications, value);
  }

  String get dashboardUrl =>
      _prefs.getString(AppConstants.prefDashboardUrl) ?? '';

  String get phoneNumber =>
      _prefs.getString(AppConstants.prefPhoneNumber) ?? '';

  Future<String> localDeviceId() async {
    final existing = _prefs.getString(AppConstants.prefLocalDeviceId);
    if (existing != null && existing.isNotEmpty) return existing;
    final random = Random.secure();
    const chars = 'abcdefghijklmnopqrstuvwxyz0123456789';
    final id = List.generate(
      16,
      (_) => chars[random.nextInt(chars.length)],
    ).join();
    await _prefs.setString(AppConstants.prefLocalDeviceId, id);
    return id;
  }

  Future<void> setPhoneNumber(String value) async {
    if (value.isEmpty) {
      await _prefs.remove(AppConstants.prefPhoneNumber);
    } else {
      await _prefs.setString(AppConstants.prefPhoneNumber, value);
    }
  }

  Map<String, dynamic> get deviceInfo {
    final raw = _prefs.getString(AppConstants.prefDeviceInfo);
    if (raw == null || raw.isEmpty) return {};
    try {
      return Map<String, dynamic>.from(jsonDecode(raw) as Map);
    } catch (_) {
      return {};
    }
  }

  Future<void> setDeviceInfo(Map<String, dynamic> value) async {
    await _prefs.setString(AppConstants.prefDeviceInfo, jsonEncode(value));
  }

  Future<void> setConfig(DeviceConfig config) async {
    await _prefs.setInt(
      AppConstants.prefPollingInterval,
      config.pollingIntervalMinutes,
    );
    await _prefs.setInt(AppConstants.prefConfigVersion, config.configVersion);
    await _prefs.setString(AppConstants.prefDashboardUrl, config.dashboardUrl);
    final preferred = config.preferredSimSubscriptionId;
    if (preferred == null) {
      await _prefs.remove(AppConstants.prefPreferredSim);
    } else {
      await _prefs.setInt(AppConstants.prefPreferredSim, preferred);
    }
  }

  List<String> get logs =>
      _prefs.getStringList(AppConstants.prefLogs) ?? const [];

  Future<void> addLog(String message) async {
    final current = List<String>.from(logs);
    final stamp = DateTime.now().toIso8601String().substring(11, 19);
    current.insert(0, '$stamp  $message');
    if (current.length > AppConstants.maxLogs) {
      current.removeRange(AppConstants.maxLogs, current.length);
    }
    await _prefs.setStringList(AppConstants.prefLogs, current);
  }

  Future<void> clearLogs() async {
    await _prefs.remove(AppConstants.prefLogs);
  }

  List<String> get processedMessageIds =>
      _prefs.getStringList(AppConstants.prefProcessedIds) ?? const [];

  Future<bool> isMessageProcessed(String id) async {
    return processedMessageIds.contains(id);
  }

  Future<void> markMessageProcessed(String id) async {
    final ids = List<String>.from(processedMessageIds);
    if (ids.contains(id)) return;
    ids.insert(0, id);
    if (ids.length > AppConstants.maxProcessedIds) {
      ids.removeRange(AppConstants.maxProcessedIds, ids.length);
    }
    await _prefs.setStringList(AppConstants.prefProcessedIds, ids);
  }

  Future<List<Map<String, dynamic>>> readInboundOutbox() async {
    await _prefs.reload();
    final raw = _prefs.getString(AppConstants.prefInboundOutbox);
    return _decodeList(raw);
  }

  Future<void> writeInboundOutbox(List<Map<String, dynamic>> items) async {
    await _prefs.setString(AppConstants.prefInboundOutbox, jsonEncode(items));
  }

  Future<void> enqueueInbound(Map<String, dynamic> item) async {
    final items = await readInboundOutbox();
    items.add(item);
    if (items.length > AppConstants.maxInboundOutbox) {
      items.removeRange(0, items.length - AppConstants.maxInboundOutbox);
    }
    await writeInboundOutbox(items);
  }

  Future<List<Map<String, dynamic>>> readStatusOutbox() async {
    await _prefs.reload();
    final raw = _prefs.getString(AppConstants.prefStatusOutbox);
    return _decodeList(raw);
  }

  Future<void> writeStatusOutbox(List<Map<String, dynamic>> items) async {
    await _prefs.setString(AppConstants.prefStatusOutbox, jsonEncode(items));
  }

  Future<void> enqueueStatus(Map<String, dynamic> item) async {
    final items = await readStatusOutbox();
    items.add(item);
    await writeStatusOutbox(items);
  }

  Future<void> clearOutboxes() async {
    await _prefs.remove(AppConstants.prefInboundOutbox);
    await _prefs.remove(AppConstants.prefStatusOutbox);
  }

  Future<void> clearPairingState() async {
    await clearOutboxes();
    await setServiceRunning(false);
    await _prefs.remove(AppConstants.prefPollingInterval);
    await _prefs.remove(AppConstants.prefPreferredSim);
    await _prefs.remove(AppConstants.prefSelectedSim);
    await _prefs.remove(AppConstants.prefConfigVersion);
    await _prefs.remove(AppConstants.prefDashboardUrl);
    await _prefs.remove(AppConstants.prefPhoneNumber);
    await _prefs.remove(AppConstants.prefDeviceInfo);
    await _prefs.remove(AppConstants.prefProcessedIds);
    await _prefs.remove(AppConstants.prefLogs);
  }

  List<Map<String, dynamic>> _decodeList(String? raw) {
    if (raw == null || raw.isEmpty) return [];
    try {
      final decoded = jsonDecode(raw);
      if (decoded is! List) return [];
      return decoded
          .whereType<Map>()
          .map((item) => Map<String, dynamic>.from(item))
          .toList();
    } catch (_) {
      return [];
    }
  }
}
