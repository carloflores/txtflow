import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

import '../models/device_config.dart';
import '../models/pairing_payload.dart';
import 'secure_store.dart';

class ApiException implements Exception {
  ApiException(this.message, {this.statusCode, this.code});

  final String message;
  final int? statusCode;
  final String? code;

  bool get isUnauthorized => statusCode == 401;
  bool get isTerminal => statusCode != null && statusCode! >= 400 && statusCode! < 500;

  @override
  String toString() => message;
}

class PairingResult {
  PairingResult({required this.credentials, required this.config});

  final PairingCredentials credentials;
  final DeviceConfig config;
}

class ApiClient {
  ApiClient(this.serverUrl, this.deviceToken);

  final String serverUrl;
  final String? deviceToken;

  Map<String, String> get _headers => {
        'Content-Type': 'application/json',
        if (deviceToken != null && deviceToken!.isNotEmpty)
          'Authorization': 'Bearer $deviceToken',
      };

  String _url(String path) => '${serverUrl.replaceAll(RegExp(r'/+$'), '')}$path';

  Future<dynamic> _request(
    String method,
    String path, {
    Map<String, dynamic>? body,
  }) async {
    final uri = Uri.parse(_url(path));
    final encoded = body == null ? null : jsonEncode(body);
    try {
      final http.Response response;
      switch (method) {
        case 'GET':
          response = await http.get(uri, headers: _headers).timeout(const Duration(seconds: 15));
          break;
        case 'POST':
          response = await http
              .post(uri, headers: _headers, body: encoded)
              .timeout(const Duration(seconds: 15));
          break;
        case 'PATCH':
          response = await http
              .patch(uri, headers: _headers, body: encoded)
              .timeout(const Duration(seconds: 15));
          break;
        default:
          throw ApiException('Unsupported request method.');
      }

      dynamic payload;
      if (response.body.isNotEmpty) {
        try {
          payload = jsonDecode(response.body);
        } catch (_) {
          payload = response.body;
        }
      }

      if (response.statusCode >= 200 && response.statusCode < 300) {
        return payload;
      }

      throw ApiException(
        _errorMessage(payload) ?? 'Request failed (${response.statusCode}).',
        statusCode: response.statusCode,
        code: _errorCode(payload),
      );
    } on ApiException {
      rethrow;
    } on TimeoutException {
      throw ApiException('The server did not respond. Check your connection.', code: 'timeout');
    } on SocketException {
      throw ApiException('Cannot reach the server. Check your network.', code: 'network');
    } on http.ClientException {
      throw ApiException('Cannot reach the server. Check your network.', code: 'network');
    }
  }

  String? _errorMessage(dynamic payload) {
    if (payload is Map) {
      final error = payload['error'];
      if (error is Map && error['message'] is String) return error['message'] as String;
      if (payload['detail'] is String) return payload['detail'] as String;
    }
    return null;
  }

  String? _errorCode(dynamic payload) {
    if (payload is Map) {
      final error = payload['error'];
      if (error is Map && error['code'] is String) return error['code'] as String;
    }
    return null;
  }

  Future<DeviceConfig> getConfig() async {
    final data = await _request('GET', '/device/v1/config');
    return DeviceConfig.fromJson(Map<String, dynamic>.from(data as Map));
  }

  Future<DeviceConfig> heartbeat(Map<String, dynamic> payload) async {
    final data = await _request('POST', '/device/v1/heartbeat', body: payload);
    return DeviceConfig.fromJson(Map<String, dynamic>.from(data as Map));
  }

  Future<List<DeviceMessage>> claimMessages() async {
    final data = await _request('GET', '/device/v1/messages');
    if (data is! List) return const [];
    return data
        .whereType<Map>()
        .map((item) => DeviceMessage.fromJson(Map<String, dynamic>.from(item)))
        .toList();
  }

  Future<void> reportStatus(
    String messageId, {
    required String status,
    String? failureCode,
    String? errorMessage,
  }) async {
    await _request(
      'POST',
      '/device/v1/messages/$messageId/status',
      body: {
        'status': status,
        if (failureCode != null && failureCode.isNotEmpty) 'failureCode': failureCode,
        if (errorMessage != null && errorMessage.isNotEmpty) 'errorMessage': errorMessage,
      },
    );
  }

  Future<void> postInbound({
    required String address,
    required String body,
    required int timestamp,
    required String externalId,
  }) async {
    await _request(
      'POST',
      '/device/v1/inbound',
      body: {
        'address': address,
        'body': body,
        'timestamp': timestamp,
        'externalId': externalId,
      },
    );
  }

  static Future<PairingResult> pairDevice({
    required String serverUrl,
    required String code,
    required String name,
    required String appVersion,
    required Map<String, dynamic> deviceInfo,
  }) async {
    final server = PairingPayload.normalizeServer(serverUrl);
    final client = ApiClient(server, null);
    final data = await client._request(
      'POST',
      '/device/v1/pair',
      body: {
        'code': code,
        'name': name,
        'platform': 'android',
        'appVersion': appVersion,
        'deviceInfo': deviceInfo,
      },
    );
    final map = Map<String, dynamic>.from(data as Map);
    final config = DeviceConfig.fromJson(Map<String, dynamic>.from(map['config'] as Map));
    return PairingResult(
      credentials: PairingCredentials(
        serverUrl: server,
        deviceToken: map['deviceToken']?.toString() ?? '',
        deviceId: map['deviceId']?.toString() ?? '',
        deviceName: config.deviceName,
        workspaceName: config.workspaceName,
      ),
      config: config,
    );
  }
}
