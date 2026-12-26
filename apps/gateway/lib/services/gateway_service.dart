import 'dart:async';

import 'package:battery_plus/battery_plus.dart';
import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:telephony/telephony.dart' hide NetworkType;
import 'package:workmanager/workmanager.dart';

import '../core/constants.dart';
import '../models/device_config.dart';
import '../models/provider_connection.dart';
import '../models/sim_card.dart';
import 'api_client.dart';
import 'device_info_service.dart';
import 'inbound_service.dart';
import 'notification_service.dart';
import 'outbox_service.dart';
import 'settings_store.dart';

enum GatewayPollStatus { ok, unpaired, unauthorized, offline }

class GatewayPollResult {
  const GatewayPollResult({
    required this.status,
    this.message,
    this.config,
    this.claimed = 0,
    this.sent = 0,
  });

  final GatewayPollStatus status;
  final String? message;
  final DeviceConfig? config;
  final int claimed;
  final int sent;
}

class GatewayService {
  GatewayService({
    required this.serverUrl,
    required this.deviceToken,
    required this.settings,
    required this.deviceInfo,
    required this.notifications,
    this.mode = ConnectionMode.platform,
    this.deviceId = '',
    this.headers = const {},
    this.capabilities = const {},
    this.whitelist = const [],
    this.webhookUrl = '',
    this.webhookHeaders = const {},
  }) : api = ApiClient(
         serverUrl,
         deviceToken,
         mode: mode,
         deviceId: deviceId,
         headers: headers,
         capabilities: capabilities,
         whitelist: whitelist,
         webhookUrl: webhookUrl,
         webhookHeaders: webhookHeaders,
       );

  final String serverUrl;
  final String deviceToken;
  final ConnectionMode mode;
  final String deviceId;
  final Map<String, String> headers;
  final Set<String> capabilities;
  final List<String> whitelist;
  final String webhookUrl;
  final Map<String, String> webhookHeaders;
  final SettingsStore settings;
  final DeviceInfoService deviceInfo;
  final NotificationService notifications;
  final ApiClient api;

  Future<GatewayPollResult> poll({required bool isBackground}) async {
    try {
      if (deviceInfo.deviceInfo.isEmpty) {
        await deviceInfo.load();
      }

      final sims = await _refreshSimsIfAllowed();
      final phoneNumber = await _resolvePhoneNumber(sims);
      final permissions = await _permissions();
      final battery = await _batteryLevel();
      final network = await _networkType();
      final configVersion = settings.configVersion;
      final lastPollAt = settings.lastPollAt;
      final selectedSim = _selectedSim(sims);
      final heartbeatPayload = {
        'appVersion': deviceInfo.appVersion,
        'serviceRunning': settings.serviceRunning,
        'isOnline': true,
        'phoneNumber': phoneNumber.isEmpty ? null : phoneNumber,
        'batteryLevel': battery,
        'networkType': network,
        'permissions': permissions,
        'sims': sims.map((sim) => sim.toJson()).toList(),
        'selectedSimSubscriptionId': selectedSim,
        'lastPollAt': lastPollAt == 0 ? null : lastPollAt,
        'deviceInfo': deviceInfo.deviceInfo.isEmpty
            ? null
            : deviceInfo.deviceInfo,
        'configVersion': configVersion,
      };

      DeviceConfig? nextConfig;
      if (api.isProviderMode) {
        await api.checkProviderHealth();
        await api.sendProviderHeartbeat(heartbeatPayload);
      } else {
        nextConfig = await api.heartbeat(heartbeatPayload);
        await settings.setConfig(nextConfig);
      }

      await settings.setPhoneNumber(phoneNumber);
      await settings.setSelectedSimSubscriptionId(selectedSim);
      await settings.setLastPollAt(DateTime.now().millisecondsSinceEpoch);

      await OutboxService.drainStatuses(api: api, settings: settings);
      await OutboxService.drainInbound(api: api, settings: settings);

      if (!(permissions['sendSms'] ?? false)) {
        await settings.addLog(
          'SMS permission missing; holding queued messages.',
        );
        return GatewayPollResult(
          status: GatewayPollStatus.ok,
          config: nextConfig,
          message: 'SMS permission is required to send.',
        );
      }

      final messages = await api.claimMessages();
      var sent = 0;
      final telephony = isBackground
          ? Telephony.backgroundInstance
          : Telephony.instance;
      final simId = selectedSim ?? -1;

      for (final message in messages) {
        try {
          await telephony.sendSmsWithSim(
            to: message.address,
            message: message.body,
            subscriptionId: simId,
            clientMessageId: message.id,
            serverMessageId: message.id,
          );
          sent++;
          await settings.addLog('Outbound SMS accepted by the radio.');
        } catch (error) {
          await settings.addLog('Outbound SMS ${message.id} failed: $error');
          await OutboxService.enqueueSendFailure(
            settings: settings,
            message: message,
          );
        }
      }

      await OutboxService.drainStatuses(api: api, settings: settings);

      return GatewayPollResult(
        status: GatewayPollStatus.ok,
        config: nextConfig,
        claimed: messages.length,
        sent: sent,
      );
    } on ApiException catch (error) {
      if (error.isUnauthorized) {
        await settings.addLog(
          'The device token was rejected. Re-pair the phone.',
        );
        return GatewayPollResult(
          status: GatewayPollStatus.unauthorized,
          message:
              'This device was disconnected. Re-pair it from the dashboard.',
        );
      }
      await settings.addLog('Gateway sync failed: ${error.message}');
      return GatewayPollResult(
        status: GatewayPollStatus.offline,
        message: error.message,
      );
    } catch (error) {
      await settings.addLog('Gateway sync failed: $error');
      return GatewayPollResult(
        status: GatewayPollStatus.offline,
        message: error.toString(),
      );
    }
  }

  Future<Map<String, bool>> _permissions() async {
    final sms = await Permission.sms.isGranted;
    final phone = await Permission.phone.isGranted;
    final notification = await Permission.notification.isGranted;
    final battery = await Permission.ignoreBatteryOptimizations.isGranted;
    return {
      'sendSms': sms,
      'receiveSms': sms,
      'phoneState': phone,
      'notifications': notification,
      'batteryOptimization': battery,
    };
  }

  Future<List<SimCard>> _refreshSimsIfAllowed() async {
    if (!await Permission.phone.isGranted) return const [];
    return deviceInfo.refreshSims();
  }

  Future<String> _resolvePhoneNumber(List<SimCard> sims) async {
    final systemNumber = await deviceInfo.getSystemPhoneNumber();
    if (systemNumber != null && systemNumber.isNotEmpty) return systemNumber;
    final selected = _selectedSim(sims);
    if (selected != null) {
      for (final sim in sims) {
        if (sim.subscriptionId == selected && sim.phoneNumber.isNotEmpty) {
          return sim.phoneNumber;
        }
      }
    }
    return settings.phoneNumber;
  }

  int? _selectedSim(List<SimCard> sims) {
    final preferred = settings.preferredSimSubscriptionId;
    if (preferred != null &&
        sims.any((sim) => sim.subscriptionId == preferred)) {
      return preferred;
    }
    if (sims.isNotEmpty) return sims.first.subscriptionId;
    return null;
  }

  Future<int?> _batteryLevel() async {
    try {
      return await Battery().batteryLevel;
    } catch (_) {
      return null;
    }
  }

  Future<String?> _networkType() async {
    try {
      final results = await Connectivity().checkConnectivity();
      if (results.isEmpty || results.contains(ConnectivityResult.none)) {
        return 'offline';
      }
      if (results.contains(ConnectivityResult.wifi)) return 'wifi';
      if (results.contains(ConnectivityResult.mobile)) return 'mobile';
      if (results.contains(ConnectivityResult.ethernet)) return 'ethernet';
      if (results.contains(ConnectivityResult.vpn)) return 'vpn';
      return 'online';
    } catch (_) {
      return null;
    }
  }

  Future<void> registerBackgroundTask() async {
    final interval = settings.pollingIntervalMinutes.clamp(
      AppConstants.minimumBackgroundMinutes,
      1440,
    );
    await Workmanager().cancelAll();
    await Workmanager().registerPeriodicTask(
      AppConstants.workmanagerTask,
      AppConstants.workmanagerTask,
      frequency: Duration(minutes: interval),
      initialDelay: const Duration(seconds: 10),
      constraints: Constraints(networkType: NetworkType.connected),
    );
  }

  Future<void> cancelBackgroundTask() async {
    await Workmanager().cancelAll();
  }

  Future<void> handleIncomingSms(SmsMessage message) {
    return InboundService.handle(
      message: message,
      api: api,
      settings: settings,
      notifications: notifications,
    );
  }
}
