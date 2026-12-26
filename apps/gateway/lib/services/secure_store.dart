import 'dart:convert';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../core/constants.dart';
import '../models/provider_connection.dart';

class PairingCredentials {
  const PairingCredentials({
    required this.serverUrl,
    required this.deviceToken,
    required this.deviceId,
    required this.deviceName,
    required this.workspaceName,
    this.mode = ConnectionMode.platform,
    this.providerId = '',
    this.headers = const {},
    this.capabilities = const {},
    this.pollingIntervalMinutes,
    this.whitelist = const [],
    this.webhookUrl = '',
    this.webhookHeaders = const {},
  });

  final String serverUrl;
  final String deviceToken;
  final String deviceId;
  final String deviceName;
  final String workspaceName;
  final ConnectionMode mode;
  final String providerId;
  final Map<String, String> headers;
  final Set<String> capabilities;
  final int? pollingIntervalMinutes;
  final List<String> whitelist;
  final String webhookUrl;
  final Map<String, String> webhookHeaders;

  bool get isProviderConnection => mode == ConnectionMode.providerV1;

  bool hasCapability(String capability) => capabilities.contains(capability);
}

class SecureStore {
  SecureStore({FlutterSecureStorage? storage})
    : _storage =
          storage ??
          const FlutterSecureStorage(
            aOptions: AndroidOptions(encryptedSharedPreferences: true),
          );

  final FlutterSecureStorage _storage;

  Future<PairingCredentials?> load() async {
    final serverUrl = await _storage.read(key: AppConstants.secureServerUrl);
    if (serverUrl == null || serverUrl.isEmpty) {
      return null;
    }
    final modeValue = await _storage.read(
      key: AppConstants.secureConnectionMode,
    );
    final mode = modeValue == ConnectionMode.providerV1.name
        ? ConnectionMode.providerV1
        : ConnectionMode.platform;
    final token =
        await _storage.read(key: AppConstants.secureDeviceToken) ?? '';
    if (mode == ConnectionMode.platform && token.isEmpty) {
      return null;
    }
    return PairingCredentials(
      serverUrl: serverUrl,
      deviceToken: token,
      deviceId: await _storage.read(key: AppConstants.secureDeviceId) ?? '',
      deviceName:
          await _storage.read(key: AppConstants.secureDeviceName) ??
          'Android gateway',
      workspaceName:
          await _storage.read(key: AppConstants.secureWorkspaceName) ?? '',
      mode: mode,
      providerId: await _storage.read(key: AppConstants.secureProviderId) ?? '',
      headers: _decodeHeaders(
        await _storage.read(key: AppConstants.secureGatewayHeaders),
      ),
      capabilities: _decodeList(
        await _storage.read(key: AppConstants.secureCapabilities),
      ).toSet(),
      pollingIntervalMinutes: int.tryParse(
        await _storage.read(key: AppConstants.securePollingInterval) ?? '',
      ),
      whitelist: _decodeList(
        await _storage.read(key: AppConstants.secureWhitelist),
      ),
      webhookUrl: await _storage.read(key: AppConstants.secureWebhookUrl) ?? '',
      webhookHeaders: _decodeHeaders(
        await _storage.read(key: AppConstants.secureWebhookHeaders),
      ),
    );
  }

  Future<void> save(PairingCredentials credentials) async {
    await _storage.write(
      key: AppConstants.secureServerUrl,
      value: credentials.serverUrl,
    );
    await _storage.write(
      key: AppConstants.secureDeviceToken,
      value: credentials.deviceToken,
    );
    await _storage.write(
      key: AppConstants.secureDeviceId,
      value: credentials.deviceId,
    );
    await _storage.write(
      key: AppConstants.secureDeviceName,
      value: credentials.deviceName,
    );
    await _storage.write(
      key: AppConstants.secureWorkspaceName,
      value: credentials.workspaceName,
    );
    await _storage.write(
      key: AppConstants.secureConnectionMode,
      value: credentials.mode.name,
    );
    await _writeOptional(AppConstants.secureProviderId, credentials.providerId);
    await _writeOptional(
      AppConstants.secureGatewayHeaders,
      credentials.headers.isEmpty ? '' : jsonEncode(credentials.headers),
    );
    await _writeOptional(
      AppConstants.secureCapabilities,
      credentials.capabilities.isEmpty
          ? ''
          : jsonEncode(credentials.capabilities.toList()),
    );
    await _writeOptional(
      AppConstants.securePollingInterval,
      credentials.pollingIntervalMinutes?.toString() ?? '',
    );
    await _writeOptional(
      AppConstants.secureWhitelist,
      credentials.whitelist.isEmpty ? '' : jsonEncode(credentials.whitelist),
    );
    await _writeOptional(AppConstants.secureWebhookUrl, credentials.webhookUrl);
    await _writeOptional(
      AppConstants.secureWebhookHeaders,
      credentials.webhookHeaders.isEmpty
          ? ''
          : jsonEncode(credentials.webhookHeaders),
    );
  }

  Future<void> clear() async {
    for (final key in const [
      AppConstants.secureServerUrl,
      AppConstants.secureDeviceToken,
      AppConstants.secureDeviceId,
      AppConstants.secureDeviceName,
      AppConstants.secureWorkspaceName,
      AppConstants.secureConnectionMode,
      AppConstants.secureProviderId,
      AppConstants.secureGatewayHeaders,
      AppConstants.secureCapabilities,
      AppConstants.securePollingInterval,
      AppConstants.secureWhitelist,
      AppConstants.secureWebhookUrl,
      AppConstants.secureWebhookHeaders,
    ]) {
      await _storage.delete(key: key);
    }
  }

  Future<void> _writeOptional(String key, String value) async {
    if (value.isEmpty) {
      await _storage.delete(key: key);
    } else {
      await _storage.write(key: key, value: value);
    }
  }

  Map<String, String> _decodeHeaders(String? raw) {
    if (raw == null || raw.isEmpty) return const {};
    try {
      final decoded = jsonDecode(raw);
      if (decoded is! Map) return const {};
      return decoded.map(
        (key, value) => MapEntry(key.toString(), value.toString()),
      );
    } catch (_) {
      return const {};
    }
  }

  List<String> _decodeList(String? raw) {
    if (raw == null || raw.isEmpty) return const [];
    try {
      final decoded = jsonDecode(raw);
      if (decoded is! List) return const [];
      return decoded.whereType<String>().toList(growable: false);
    } catch (_) {
      return const [];
    }
  }
}
