import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

import '../models/device_config.dart';
import '../models/pairing_payload.dart';
import '../models/provider_connection.dart';
import 'secure_store.dart';

class ApiException implements Exception {
  ApiException(this.message, {this.statusCode, this.code});

  final String message;
  final int? statusCode;
  final String? code;

  bool get isUnauthorized => statusCode == 401 || statusCode == 403;
  bool get isTerminal =>
      statusCode != null && statusCode! >= 400 && statusCode! < 500;

  @override
  String toString() => message;
}

class PairingResult {
  PairingResult({required this.credentials, required this.config});

  final PairingCredentials credentials;
  final DeviceConfig config;
}

class ApiClient {
  ApiClient(
    this.serverUrl,
    this.deviceToken, {
    this.mode = ConnectionMode.platform,
    this.deviceId = '',
    Map<String, String> headers = const {},
    this.capabilities = const {},
    this.whitelist = const [],
    this.webhookUrl = '',
    Map<String, String> webhookHeaders = const {},
    http.Client? client,
  }) : _customHeaders = Map.unmodifiable(headers),
       _webhookHeaders = Map.unmodifiable(webhookHeaders),
       _client = client ?? http.Client();

  final String serverUrl;
  final String? deviceToken;
  final ConnectionMode mode;
  final String deviceId;
  final Set<String> capabilities;
  final List<String> whitelist;
  final String webhookUrl;
  final Map<String, String> _customHeaders;
  final Map<String, String> _webhookHeaders;
  final http.Client _client;

  bool get isProviderMode => mode == ConnectionMode.providerV1;

  Map<String, String> get _headers {
    if (isProviderMode) {
      return {
        ..._customHeaders,
        'Content-Type': 'application/json',
        if (deviceId.isNotEmpty) 'X-Device-Id': deviceId,
      };
    }
    return {
      'Content-Type': 'application/json',
      if (deviceToken != null && deviceToken!.isNotEmpty)
        'Authorization': 'Bearer $deviceToken',
    };
  }

  String _url(String path) =>
      '${serverUrl.replaceAll(RegExp(r'/+$'), '')}$path';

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
          response = await _client
              .get(uri, headers: _headers)
              .timeout(const Duration(seconds: 15));
          break;
        case 'POST':
          response = await _client
              .post(uri, headers: _headers, body: encoded)
              .timeout(const Duration(seconds: 15));
          break;
        case 'PATCH':
          response = await _client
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
      throw ApiException(
        'The server did not respond. Check your connection.',
        code: 'timeout',
      );
    } on SocketException {
      throw ApiException(
        'Cannot reach the server. Check your network.',
        code: 'network',
      );
    } on http.ClientException {
      throw ApiException(
        'Cannot reach the server. Check your network.',
        code: 'network',
      );
    }
  }

  String? _errorMessage(dynamic payload) {
    if (payload is Map) {
      final error = payload['error'];
      if (error is Map && error['message'] is String) {
        return error['message'] as String;
      }
      if (payload['message'] is String) return payload['message'] as String;
      if (payload['detail'] is String) return payload['detail'] as String;
    }
    return null;
  }

  String? _errorCode(dynamic payload) {
    if (payload is Map) {
      final error = payload['error'];
      if (error is Map && error['code'] is String) {
        return error['code'] as String;
      }
      if (error is String) return error;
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

  Future<void> sendProviderHeartbeat(Map<String, dynamic> payload) async {
    if (!capabilities.contains(ProviderCapability.heartbeat)) return;
    await _request('POST', '/heartbeat', body: payload);
  }

  Future<void> checkProviderHealth() async {
    if (!capabilities.contains(ProviderCapability.healthCheck)) return;
    await _request('GET', '/health-check');
  }

  Future<List<DeviceMessage>> claimMessages() async {
    final data = await _request(
      'GET',
      isProviderMode ? '/messages' : '/device/v1/messages',
    );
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
    if (isProviderMode) {
      await _request(
        'POST',
        '/message/status',
        body: {
          'id': messageId,
          'status': status,
          if (errorMessage != null && errorMessage.isNotEmpty)
            'errorMessage': errorMessage,
        },
      );
      return;
    }
    await _request(
      'POST',
      '/device/v1/messages/$messageId/status',
      body: {
        'status': status,
        if (failureCode != null && failureCode.isNotEmpty)
          'failureCode': failureCode,
        if (errorMessage != null && errorMessage.isNotEmpty)
          'errorMessage': errorMessage,
      },
    );
  }

  Future<void> postInbound({
    required String address,
    required String body,
    required int timestamp,
    required String externalId,
  }) async {
    if (isProviderMode) {
      await _request(
        'POST',
        '/inbound',
        body: {
          'id': externalId,
          'from': address,
          'body': body,
          'receivedAt': DateTime.fromMillisecondsSinceEpoch(
            timestamp,
          ).toUtc().toIso8601String(),
        },
      );
      return;
    }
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

  bool isSenderAllowed(String address) {
    if (whitelist.isEmpty) return true;
    final senderKey = _phoneKey(address);
    return whitelist.any((number) => _phoneKey(number) == senderKey);
  }

  Future<void> sendWebhookEvent({
    required String eventType,
    required String description,
    Map<String, dynamic>? message,
    Map<String, dynamic>? metadata,
  }) async {
    if (!isProviderMode || webhookUrl.isEmpty) return;
    final payload = {
      'id':
          '${DateTime.now().toUtc().microsecondsSinceEpoch}-${deviceId.isEmpty ? 'device' : deviceId}',
      'type': eventType,
      'occurredAt': DateTime.now().toUtc().toIso8601String(),
      'description': description,
      'device': {'id': deviceId},
      if (message != null) 'message': message,
      'metadata': metadata ?? <String, dynamic>{},
    };
    try {
      await _client
          .post(
            Uri.parse(webhookUrl),
            headers: {
              ..._webhookHeaders,
              'Content-Type': 'application/json',
              'User-Agent': 'TxtFlow-Gateway-Webhooks/1.0',
              'X-TxtFlow-Event': eventType,
            },
            body: jsonEncode(payload),
          )
          .timeout(const Duration(seconds: 10));
    } catch (_) {
      // Provider webhooks are best effort. Runtime APIs remain the source of truth.
    }
  }

  static String _phoneKey(String value) {
    final digits = value.replaceAll(RegExp(r'\D'), '');
    return digits.length > 10 ? digits.substring(digits.length - 10) : digits;
  }

  static Future<PairingResult> pairDevice({
    required String serverUrl,
    required String code,
    required String name,
    required String appVersion,
    required Map<String, dynamic> deviceInfo,
    http.Client? client,
  }) async {
    final server = PairingPayload.normalizeServer(serverUrl);
    final api = ApiClient(server, null, client: client);
    final data = await api._request(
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
    final config = DeviceConfig.fromJson(
      Map<String, dynamic>.from(map['config'] as Map),
    );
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
