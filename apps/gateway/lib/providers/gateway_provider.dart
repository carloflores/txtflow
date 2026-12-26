import 'dart:async';

import 'package:flutter/material.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:telephony/telephony.dart';
import 'package:url_launcher/url_launcher.dart';

import '../background/background_sms_handler.dart';
import '../core/constants.dart';
import '../models/device_config.dart';
import '../models/pairing_payload.dart';
import '../models/provider_connection.dart';
import '../models/sim_card.dart';
import '../services/api_client.dart';
import '../services/device_info_service.dart';
import '../services/gateway_service.dart';
import '../services/notification_service.dart';
import '../services/provider_pairing_service.dart';
import '../services/secure_store.dart';
import '../services/settings_store.dart';

class GatewayProvider extends ChangeNotifier with WidgetsBindingObserver {
  GatewayProvider({
    required this.settings,
    required this.secureStore,
    required this.deviceInfo,
    required this.notifications,
    ProviderPairingService? pairingService,
  }) : _pairingService = pairingService ?? ProviderPairingService();

  final SettingsStore settings;
  final SecureStore secureStore;
  final DeviceInfoService deviceInfo;
  final NotificationService notifications;
  final ProviderPairingService _pairingService;

  PairingCredentials? _credentials;
  GatewayService? _service;
  DeviceConfig? _config;
  List<SimCard> _sims = const [];
  Map<String, bool> _permissions = const {};
  List<String> _logs = const [];
  Timer? _timer;

  bool _initialized = false;
  bool _pairing = false;
  bool _busy = false;
  bool _serviceRunning = false;
  bool _telephonyRegistered = false;
  bool _notificationsEnabled = true;
  String? _error;
  String? _lastCheckMessage;
  DateTime? _lastCheckedAt;

  bool get initialized => _initialized;
  bool get paired => _credentials != null;
  bool get isProviderConnection => _credentials?.isProviderConnection ?? false;
  bool get pairing => _pairing;
  bool get busy => _busy;
  bool get serviceRunning => _serviceRunning;
  bool get notificationsEnabled => _notificationsEnabled;
  DeviceConfig? get config => _config;
  PairingCredentials? get credentials => _credentials;
  List<SimCard> get sims => List.unmodifiable(_sims);
  Map<String, bool> get permissions => Map.unmodifiable(_permissions);
  List<String> get logs => List.unmodifiable(_logs);
  String? get error => _error;
  String? get lastCheckMessage => _lastCheckMessage;
  DateTime? get lastCheckedAt => _lastCheckedAt;
  String get appVersion => deviceInfo.appVersion;
  String get deviceName =>
      _config?.deviceName ?? _credentials?.deviceName ?? deviceInfo.deviceName;
  String? get serverHost {
    final url = _credentials?.serverUrl;
    if (url == null) return null;
    return Uri.tryParse(url)?.host;
  }

  Future<void> init() async {
    WidgetsBinding.instance.addObserver(this);
    await settings.init();
    await deviceInfo.load();
    _logs = List<String>.from(settings.logs);
    _notificationsEnabled = settings.notificationsEnabled;
    _serviceRunning = settings.serviceRunning;
    notifyListeners();

    await _restorePairing();
    _initialized = true;
    notifyListeners();
  }

  Future<void> _restorePairing() async {
    try {
      final credentials = await secureStore.load();
      if (credentials == null) {
        notifyListeners();
        return;
      }
      if (!PairingPayload.isAllowedServerUrl(credentials.serverUrl)) {
        await secureStore.clear();
        await settings.addLog('Stored server URL is not secure; pair again.');
        notifyListeners();
        return;
      }
      _credentials = credentials;
      _attachService();
      await _refreshConfig();
      await refreshDeviceDetails();
      await _ensureTelephonyListener();
      if (_serviceRunning) {
        await _service?.registerBackgroundTask();
        _startTimer();
        unawaited(checkNow(silent: true));
      }
    } catch (error) {
      _error = error.toString();
      await settings.addLog('Restore failed: $error');
    } finally {
      notifyListeners();
    }
  }

  void _attachService() {
    final credentials = _credentials;
    if (credentials == null) return;
    _service = GatewayService(
      serverUrl: credentials.serverUrl,
      deviceToken: credentials.deviceToken,
      settings: settings,
      deviceInfo: deviceInfo,
      notifications: notifications,
      mode: credentials.mode,
      deviceId: credentials.deviceId,
      headers: credentials.headers,
      capabilities: credentials.capabilities,
      whitelist: credentials.whitelist,
      webhookUrl: credentials.webhookUrl,
      webhookHeaders: credentials.webhookHeaders,
    );
  }

  DeviceConfig _providerConfig(PairingCredentials credentials) {
    return DeviceConfig(
      deviceId: credentials.deviceId,
      workspaceId: '',
      workspaceName: credentials.workspaceName,
      deviceName: credentials.deviceName,
      pollingIntervalMinutes: credentials.pollingIntervalMinutes ?? 5,
      foregroundPollSeconds: AppConstants.foregroundPollSeconds,
      preferredSimSubscriptionId: null,
      configVersion: 1,
      minPollingIntervalMinutes: 5,
      maxPollingIntervalMinutes: 1440,
      dashboardUrl: '',
      serverTime: DateTime.now(),
    );
  }

  Future<void> _refreshConfig() async {
    final credentials = _credentials;
    final service = _service;
    if (credentials == null || service == null) return;
    if (credentials.isProviderConnection) {
      final config = _providerConfig(credentials);
      _config = config;
      await settings.setConfig(config);
      _serviceRunning = settings.serviceRunning;
      return;
    }
    final config = await service.api.getConfig();
    _config = config;
    await settings.setConfig(config);
    _serviceRunning = settings.serviceRunning;
  }

  Future<String?> _activatePairing(
    PairingCredentials credentials,
    DeviceConfig config,
    String logMessage,
  ) async {
    await secureStore.save(credentials);
    await settings.setLastServerUrl(credentials.serverUrl);
    await settings.setConfig(config);
    await settings.setServiceRunning(true);
    await settings.addLog(logMessage);
    _credentials = credentials;
    _config = config;
    _serviceRunning = true;
    _attachService();
    await refreshDeviceDetails();
    await _ensureTelephonyListener();
    await _service?.registerBackgroundTask();
    _startTimer();
    unawaited(checkNow(silent: true));
    return null;
  }

  Future<String?> pair(PairingPayload payload) async {
    _pairing = true;
    _error = null;
    notifyListeners();
    try {
      await deviceInfo.load();
      final result = await ApiClient.pairDevice(
        serverUrl: payload.serverUrl,
        code: payload.code,
        name: deviceInfo.deviceName,
        appVersion: deviceInfo.appVersion,
        deviceInfo: deviceInfo.deviceInfo,
      );
      return await _activatePairing(
        result.credentials,
        result.config,
        'Paired with ${result.credentials.workspaceName}.',
      );
    } on ApiException catch (error) {
      _error = error.message;
      return error.message;
    } catch (error) {
      _error = error.toString();
      return 'Could not pair this phone.';
    } finally {
      _pairing = false;
      notifyListeners();
    }
  }

  Future<String?> pairWithProvider(ProviderQrPayload payload) async {
    _pairing = true;
    _error = null;
    notifyListeners();
    try {
      await deviceInfo.load();
      final manifest = await _pairingService.exchange(
        payload,
        deviceId: await settings.localDeviceId(),
        deviceName: deviceInfo.deviceName,
        appVersion: deviceInfo.appVersion,
        deviceInfo: deviceInfo.deviceInfo,
      );
      final credentials = PairingCredentials(
        serverUrl: manifest.gatewayUrl,
        deviceToken: '',
        deviceId: manifest.connectionId,
        deviceName: deviceInfo.deviceName,
        workspaceName: manifest.providerName,
        mode: ConnectionMode.providerV1,
        providerId: manifest.providerId,
        headers: manifest.gatewayHeaders,
        capabilities: manifest.capabilities,
        pollingIntervalMinutes: manifest.pollingIntervalMinutes ?? 5,
        whitelist: manifest.whitelist ?? const [],
        webhookUrl: manifest.webhookUrl ?? '',
        webhookHeaders: manifest.webhookHeaders,
      );
      return await _activatePairing(
        credentials,
        _providerConfig(credentials),
        'Connected to ${manifest.providerName}.',
      );
    } on ProviderPairingException catch (error) {
      _error = error.message;
      return error.message;
    } catch (error) {
      _error = error.toString();
      return 'Could not connect to this provider.';
    } finally {
      _pairing = false;
      notifyListeners();
    }
  }

  Future<void> refreshDeviceDetails() async {
    try {
      final sms = await Permission.sms.isGranted;
      final phone = await Permission.phone.isGranted;
      final notification = await Permission.notification.isGranted;
      final battery = await Permission.ignoreBatteryOptimizations.isGranted;
      _permissions = {
        'sendSms': sms,
        'receiveSms': sms,
        'phoneState': phone,
        'notifications': notification,
        'batteryOptimization': battery,
      };

      _sims = phone ? await deviceInfo.refreshSims() : const [];
      final number = await deviceInfo.getSystemPhoneNumber();
      if (number != null && number.isNotEmpty) {
        await settings.setPhoneNumber(number);
      }
      if (sms) {
        await _ensureTelephonyListener();
      }
    } catch (error) {
      await settings.addLog('Permission refresh failed: $error');
    } finally {
      await _refreshLogs();
      notifyListeners();
    }
  }

  Future<void> checkNow({bool silent = false}) async {
    if (_busy || !paired) return;
    _busy = true;
    _error = null;
    if (!silent) notifyListeners();
    try {
      final service = _service;
      if (service == null) return;
      final previousInterval = settings.pollingIntervalMinutes;
      final result = await service.poll(isBackground: false);
      if (result.config != null) {
        _config = result.config;
      }
      if (result.status == GatewayPollStatus.unauthorized) {
        _error = result.message ?? 'This device was disconnected.';
        if (isProviderConnection) {
          _timer?.cancel();
          _timer = null;
          _serviceRunning = false;
          await settings.setServiceRunning(false);
          await _service?.cancelBackgroundTask();
        }
      } else if (result.status == GatewayPollStatus.offline) {
        _error = result.message ?? 'The server is unreachable.';
      } else {
        _lastCheckMessage = result.claimed > 0
            ? 'Checked: ${result.claimed} message(s), ${result.sent} sent.'
            : 'Checked: no new messages.';
        _lastCheckedAt = DateTime.now();
        if (_serviceRunning &&
            settings.pollingIntervalMinutes != previousInterval) {
          await service.registerBackgroundTask();
        }
      }
      await refreshDeviceDetails();
    } finally {
      _busy = false;
      await _refreshLogs();
      notifyListeners();
    }
  }

  Future<void> setServiceRunning(bool value) async {
    if (!paired) return;
    _serviceRunning = value;
    await settings.setServiceRunning(value);
    if (value) {
      await _service?.registerBackgroundTask();
      _startTimer();
      await settings.addLog('Gateway service resumed.');
      unawaited(checkNow(silent: true));
    } else {
      _timer?.cancel();
      _timer = null;
      await _service?.cancelBackgroundTask();
      await settings.addLog('Gateway service paused.');
    }
    notifyListeners();
  }

  Future<void> requestPermission(String key) async {
    try {
      switch (key) {
        case 'sms':
          await Permission.sms.request();
          break;
        case 'phone':
          await Permission.phone.request();
          break;
        case 'notifications':
          await Permission.notification.request();
          break;
        case 'battery':
          await deviceInfo.openBatteryOptimizationSettings();
          break;
      }
    } finally {
      await refreshDeviceDetails();
      if (_serviceRunning && (key == 'sms' || key == 'phone')) {
        unawaited(checkNow(silent: true));
      }
    }
  }

  Future<void> openAppSettings() => deviceInfo.openAppSettings();

  Future<void> openBatterySettings() =>
      deviceInfo.openBatteryOptimizationSettings();

  Future<void> openDashboard() async {
    if (isProviderConnection) return;
    await _openTrusted(_config?.dashboardUrl ?? _credentials?.serverUrl);
  }

  Future<void> openDocs() async {
    if (isProviderConnection) return;
    final base = _config?.dashboardUrl ?? _credentials?.serverUrl;
    if (base == null || base.isEmpty) return;
    await _openTrusted('${base.replaceAll(RegExp(r'/+$'), '')}/docs');
  }

  Future<void> _openTrusted(String? url) async {
    if (url == null || url.isEmpty || !PairingPayload.isAllowedServerUrl(url)) {
      return;
    }
    final uri = Uri.tryParse(url);
    if (uri != null) {
      await launchUrl(uri, mode: LaunchMode.externalApplication);
    }
  }

  Future<void> setNotificationsEnabled(bool value) async {
    _notificationsEnabled = value;
    await settings.setNotificationsEnabled(value);
    notifyListeners();
  }

  Future<void> clearLogs() async {
    await settings.clearLogs();
    _logs = const [];
    notifyListeners();
  }

  Future<void> unpair() async {
    _timer?.cancel();
    _timer = null;
    await _service?.cancelBackgroundTask();
    await secureStore.clear();
    await settings.clearPairingState();
    await settings.addLog('Device unpaired.');
    _credentials = null;
    _service = null;
    _config = null;
    _sims = const [];
    _permissions = const {};
    _serviceRunning = false;
    _telephonyRegistered = false;
    _error = null;
    _lastCheckMessage = null;
    await _refreshLogs();
    notifyListeners();
  }

  Future<void> handleIncomingSms(SmsMessage message) async {
    final service = _service;
    if (service == null) return;
    await service.handleIncomingSms(message);
    await _refreshLogs();
    notifyListeners();
  }

  Future<void> _ensureTelephonyListener() async {
    if (_telephonyRegistered) return;
    if (!await Permission.sms.isGranted) return;
    try {
      Telephony.instance.listenIncomingSms(
        onNewMessage: (message) {
          unawaited(handleIncomingSms(message));
        },
        onBackgroundMessage: backgroundMessageHandler,
        listenInBackground: true,
      );
      _telephonyRegistered = true;
      await settings.addLog('Incoming SMS listener registered.');
    } catch (error) {
      await settings.addLog('Incoming SMS listener failed: $error');
    }
  }

  void _startTimer() {
    _timer?.cancel();
    if (!_serviceRunning) return;
    final seconds =
        _config?.foregroundPollSeconds ?? AppConstants.foregroundPollSeconds;
    _timer = Timer.periodic(Duration(seconds: seconds), (_) {
      if (!_busy) {
        unawaited(checkNow(silent: true));
      }
    });
  }

  Future<void> _refreshLogs() async {
    _logs = List<String>.from(settings.logs);
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      _startTimer();
      if (_serviceRunning) unawaited(checkNow(silent: true));
    } else if (state == AppLifecycleState.paused ||
        state == AppLifecycleState.inactive) {
      _timer?.cancel();
      _timer = null;
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _timer?.cancel();
    super.dispose();
  }
}
