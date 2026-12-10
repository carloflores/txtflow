import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../core/constants.dart';

class PairingCredentials {
  const PairingCredentials({
    required this.serverUrl,
    required this.deviceToken,
    required this.deviceId,
    required this.deviceName,
    required this.workspaceName,
  });

  final String serverUrl;
  final String deviceToken;
  final String deviceId;
  final String deviceName;
  final String workspaceName;
}

class SecureStore {
  SecureStore({FlutterSecureStorage? storage})
      : _storage = storage ??
            const FlutterSecureStorage(
              aOptions: AndroidOptions(encryptedSharedPreferences: true),
            );

  final FlutterSecureStorage _storage;

  Future<PairingCredentials?> load() async {
    final serverUrl = await _storage.read(key: AppConstants.secureServerUrl);
    final token = await _storage.read(key: AppConstants.secureDeviceToken);
    if (serverUrl == null || serverUrl.isEmpty || token == null || token.isEmpty) {
      return null;
    }
    return PairingCredentials(
      serverUrl: serverUrl,
      deviceToken: token,
      deviceId: await _storage.read(key: AppConstants.secureDeviceId) ?? '',
      deviceName: await _storage.read(key: AppConstants.secureDeviceName) ?? 'Android gateway',
      workspaceName: await _storage.read(key: AppConstants.secureWorkspaceName) ?? '',
    );
  }

  Future<void> save(PairingCredentials credentials) async {
    await _storage.write(key: AppConstants.secureServerUrl, value: credentials.serverUrl);
    await _storage.write(key: AppConstants.secureDeviceToken, value: credentials.deviceToken);
    await _storage.write(key: AppConstants.secureDeviceId, value: credentials.deviceId);
    await _storage.write(key: AppConstants.secureDeviceName, value: credentials.deviceName);
    await _storage.write(key: AppConstants.secureWorkspaceName, value: credentials.workspaceName);
  }

  Future<void> clear() async {
    await _storage.delete(key: AppConstants.secureServerUrl);
    await _storage.delete(key: AppConstants.secureDeviceToken);
    await _storage.delete(key: AppConstants.secureDeviceId);
    await _storage.delete(key: AppConstants.secureDeviceName);
    await _storage.delete(key: AppConstants.secureWorkspaceName);
  }
}
