import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

import '../models/provider_connection.dart';

class ProviderPairingException implements Exception {
  const ProviderPairingException(this.message);

  final String message;

  @override
  String toString() => message;
}

/// Exchanges a scanned provider pairing code for a connection manifest.
class ProviderPairingService {
  ProviderPairingService({http.Client? client}) : _client = client;

  final http.Client? _client;

  static const Duration _timeout = Duration(seconds: 15);

  Future<ProviderManifest> exchange(
    ProviderQrPayload payload, {
    required String deviceId,
    required String deviceName,
    required String appVersion,
    Map<String, dynamic> deviceInfo = const {},
  }) async {
    final client = _client ?? http.Client();
    final uri = Uri.parse(payload.pairingEndpoint);
    final body = jsonEncode({
      'protocolVersion': providerProtocolVersion,
      'code': payload.code,
      'device': {
        'id': deviceId,
        'name': deviceName,
        'platform': 'android',
        'appVersion': appVersion,
        if (deviceInfo['manufacturer'] != null)
          'manufacturer': deviceInfo['manufacturer'].toString(),
        if (deviceInfo['model'] != null)
          'model': deviceInfo['model'].toString(),
        if (deviceInfo['androidVersion'] != null)
          'androidVersion': deviceInfo['androidVersion'].toString(),
      },
    });

    try {
      final response = await client
          .post(
            uri,
            headers: const {
              'Content-Type': 'application/json',
              'Accept': 'application/json',
            },
            body: body,
          )
          .timeout(_timeout);

      if (response.statusCode < 200 || response.statusCode >= 300) {
        throw ProviderPairingException(
          _messageForError(response.statusCode, response.body),
        );
      }

      final decoded = _decodeJson(response.body);
      if (decoded is! Map) {
        throw const ProviderPairingException(
          'The provider returned an invalid pairing response.',
        );
      }

      try {
        return ProviderManifest.fromJson(Map<String, dynamic>.from(decoded));
      } on FormatException catch (error) {
        throw ProviderPairingException(
          'The provider returned an invalid connection: ${error.message}',
        );
      }
    } on ProviderPairingException {
      rethrow;
    } on TimeoutException {
      throw const ProviderPairingException(
        'The provider did not respond in time. Try again with a new QR code.',
      );
    } on SocketException {
      throw const ProviderPairingException(
        'Could not reach the provider. Check your connection and try again.',
      );
    } on http.ClientException {
      throw const ProviderPairingException(
        'Could not reach the provider. Check your connection and try again.',
      );
    } finally {
      if (_client == null) {
        client.close();
      }
    }
  }

  static Object? _decodeJson(String body) {
    try {
      return jsonDecode(body);
    } on FormatException {
      return null;
    }
  }

  static String _messageForError(int statusCode, String body) {
    final serverMessage = _serverMessage(body);
    switch (statusCode) {
      case 400:
        return serverMessage ??
            'This pairing QR code is invalid or incomplete.';
      case 401:
      case 403:
        return serverMessage ??
            'This pairing code was rejected. Ask for a new QR code.';
      case 404:
        return 'This provider does not support TxtFlow pairing.';
      case 409:
      case 410:
        return serverMessage ??
            'This pairing QR code has already been used or has expired.';
      case 429:
        return 'Too many pairing attempts. Wait a moment and request a new QR code.';
      default:
        if (statusCode >= 500) {
          return 'The provider is having trouble right now. Try again shortly.';
        }
        return serverMessage ??
            'The provider rejected the pairing request (HTTP $statusCode).';
    }
  }

  static String? _serverMessage(String body) {
    final decoded = _decodeJson(body);
    if (decoded is! Map) {
      return null;
    }
    final raw = decoded['message'] ?? decoded['error'];
    if (raw is! String) {
      return null;
    }
    final normalized = raw.replaceAll(RegExp(r'\s+'), ' ').trim();
    if (normalized.isEmpty) {
      return null;
    }
    return normalized.length > 180
        ? '${normalized.substring(0, 180)}...'
        : normalized;
  }
}
