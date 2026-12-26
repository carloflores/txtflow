import 'package:flutter/foundation.dart';

/// Runtime protocol used by the active connection.
enum ConnectionMode { platform, providerV1 }

/// Names used by the provider connection protocol and stored on the device.
class ProviderConnectionMode {
  static const String legacy = 'legacy';
  static const String providerV1 = 'providerV1';
}

class ProviderCapability {
  static const String healthCheck = 'healthCheck';
  static const String heartbeat = 'heartbeat';
  static const Set<String> supported = {healthCheck, heartbeat};
}

const int providerProtocolVersion = 1;
const int minProviderPollingIntervalMinutes = 5;
const int maxProviderPollingIntervalMinutes = 1440;

/// Validates URLs that can be returned by a QR code or pairing response.
///
/// Release builds only accept HTTPS. Debug builds also accept HTTP on local
/// development hosts so a provider can be tested against a laptop or emulator.
class ConnectionUrlValidator {
  static const Set<String> _localHosts = {
    'localhost',
    '127.0.0.1',
    '::1',
    '10.0.2.2',
  };

  static bool isAllowedLocalHost(String host) {
    return _localHosts.contains(host.toLowerCase());
  }

  static String normalizeBaseUrl(String value) {
    final trimmed = value.trim().replaceAll(RegExp(r'/+$'), '');
    final uri = Uri.tryParse(trimmed);
    if (uri == null || uri.host.isEmpty || uri.userInfo.isNotEmpty) {
      throw const FormatException('Enter a valid provider URL.');
    }
    if (uri.hasQuery || uri.hasFragment) {
      throw const FormatException(
        'Provider URLs must not contain a query string or fragment.',
      );
    }
    if (uri.scheme == 'https') {
      return trimmed;
    }
    if (uri.scheme == 'http' && kDebugMode && isAllowedLocalHost(uri.host)) {
      return trimmed;
    }
    throw const FormatException('Provider URLs must use HTTPS.');
  }

  static String validateEndpointUrl(String value, {String label = 'URL'}) {
    final normalized = normalizeBaseUrl(value);
    if (Uri.parse(normalized).scheme.isEmpty) {
      throw FormatException('$label is invalid.');
    }
    return normalized;
  }
}

/// The validated contents of a provider-issued QR code.
///
/// QR codes only carry the provider base URL and a short-lived, single-use
/// pairing code. Long-lived credentials arrive in the pairing response.
@immutable
class ProviderQrPayload {
  const ProviderQrPayload({required this.serverUrl, required this.code});

  final String serverUrl;
  final String code;

  static const String uriScheme = 'txtflow';
  static const String uriHost = 'connect';
  static const String uriPath = '/v1';

  static ProviderQrPayload? tryParse(String raw) {
    try {
      return parse(raw);
    } on FormatException {
      return null;
    }
  }

  static ProviderQrPayload parse(String raw) {
    final value = raw.trim();
    if (value.isEmpty) {
      throw const FormatException('QR code is empty.');
    }

    final uri = Uri.tryParse(value);
    if (uri == null ||
        uri.scheme != uriScheme ||
        uri.host != uriHost ||
        uri.path != uriPath) {
      throw const FormatException('Not a TxtFlow provider QR code.');
    }

    final serverValue = uri.queryParameters['server'] ?? '';
    final code = (uri.queryParameters['code'] ?? '').trim();
    if (serverValue.isEmpty) {
      throw const FormatException('Provider server URL is missing.');
    }
    if (code.isEmpty || code.length > 512 || code.contains(RegExp(r'\s'))) {
      throw const FormatException('Pairing code is invalid.');
    }

    final server = ConnectionUrlValidator.normalizeBaseUrl(serverValue);
    return ProviderQrPayload(serverUrl: server, code: code);
  }

  String get pairingEndpoint => '$serverUrl/txtflow/v1/pair';

  String get displayHost => Uri.parse(serverUrl).host;
}

/// One connection returned by a provider's pairing exchange.
///
/// [gatewayHeaders] and [webhookHeaders] contain secrets. Keep them out of
/// logs, previews, and QR codes.
@immutable
class ProviderManifest {
  const ProviderManifest({
    required this.protocolVersion,
    required this.connectionId,
    required this.providerId,
    required this.providerName,
    required this.gatewayUrl,
    required this.gatewayHeaders,
    required this.webhookUrl,
    required this.webhookHeaders,
    required this.pollingIntervalMinutes,
    required this.whitelist,
    required this.capabilities,
  });

  final int protocolVersion;
  final String connectionId;
  final String providerId;
  final String providerName;
  final String gatewayUrl;
  final Map<String, String> gatewayHeaders;
  final String? webhookUrl;
  final Map<String, String> webhookHeaders;
  final int? pollingIntervalMinutes;
  final List<String>? whitelist;
  final Set<String> capabilities;

  bool hasCapability(String capability) => capabilities.contains(capability);

  static ProviderManifest fromJson(Map<String, dynamic> json) {
    final version = _readInt(json['protocolVersion'], 'protocolVersion');
    if (version != providerProtocolVersion) {
      throw FormatException('Unsupported provider protocol version: $version.');
    }

    final connectionId = _readString(json['connectionId'], 'connectionId');
    final provider = _readMap(json['provider'], 'provider');
    final providerId = _readString(provider['id'], 'provider.id');
    final providerName = _readString(provider['name'], 'provider.name');

    final gateway = _readMap(json['gateway'], 'gateway');
    final gatewayUrl = ConnectionUrlValidator.validateEndpointUrl(
      _readString(gateway['url'], 'gateway.url'),
      label: 'Gateway URL',
    );
    final gatewayHeaders = _readHeaders(
      gateway['headers'],
      fieldName: 'gateway.headers',
    );

    String? webhookUrl;
    Map<String, String> webhookHeaders = const {};
    if (json['webhook'] != null) {
      final webhook = _readMap(json['webhook'], 'webhook');
      webhookUrl = ConnectionUrlValidator.validateEndpointUrl(
        _readString(webhook['url'], 'webhook.url'),
        label: 'Webhook URL',
      );
      webhookHeaders = _readHeaders(
        webhook['headers'],
        fieldName: 'webhook.headers',
      );
    }

    int? pollingInterval;
    List<String>? whitelist;
    if (json['settings'] != null) {
      final settings = _readMap(json['settings'], 'settings');
      if (settings['pollingIntervalMinutes'] != null) {
        final interval = _readInt(
          settings['pollingIntervalMinutes'],
          'settings.pollingIntervalMinutes',
        );
        if (interval < minProviderPollingIntervalMinutes ||
            interval > maxProviderPollingIntervalMinutes) {
          throw const FormatException(
            'Polling interval must be between 5 and 1440 minutes.',
          );
        }
        pollingInterval = interval;
      }
      if (settings['whitelist'] != null) {
        final rawWhitelist = settings['whitelist'];
        if (rawWhitelist is! List) {
          throw const FormatException('settings.whitelist must be a list.');
        }
        final numbers = <String>[];
        for (final item in rawWhitelist) {
          if (item is! String) {
            throw const FormatException(
              'settings.whitelist entries must be strings.',
            );
          }
          final normalized = item.trim();
          if (normalized.isNotEmpty) {
            numbers.add(normalized);
          }
        }
        whitelist = List.unmodifiable(numbers);
      }
    }

    final capabilities = <String>{};
    if (json['capabilities'] != null) {
      final rawCapabilities = json['capabilities'];
      if (rawCapabilities is! List) {
        throw const FormatException('capabilities must be a list.');
      }
      for (final item in rawCapabilities) {
        if (item is String && ProviderCapability.supported.contains(item)) {
          capabilities.add(item);
        }
      }
    }

    return ProviderManifest(
      protocolVersion: version,
      connectionId: connectionId,
      providerId: providerId,
      providerName: providerName,
      gatewayUrl: gatewayUrl,
      gatewayHeaders: Map.unmodifiable(gatewayHeaders),
      webhookUrl: webhookUrl,
      webhookHeaders: Map.unmodifiable(webhookHeaders),
      pollingIntervalMinutes: pollingInterval,
      whitelist: whitelist,
      capabilities: Set.unmodifiable(capabilities),
    );
  }

  /// A key/value view that is safe to show in a settings preview.
  List<String> get gatewayHeaderNames =>
      gatewayHeaders.keys.toList(growable: false);

  List<String> get webhookHeaderNames =>
      webhookHeaders.keys.toList(growable: false);

  static String _readString(Object? value, String fieldName) {
    if (value is! String || value.trim().isEmpty) {
      throw FormatException('$fieldName is required.');
    }
    final trimmed = value.trim();
    if (trimmed.length > 512) {
      throw FormatException('$fieldName is too long.');
    }
    return trimmed;
  }

  static int _readInt(Object? value, String fieldName) {
    if (value is! int) {
      throw FormatException('$fieldName must be an integer.');
    }
    return value;
  }

  static Map<String, dynamic> _readMap(Object? value, String fieldName) {
    if (value is! Map) {
      throw FormatException('$fieldName must be an object.');
    }
    return Map<String, dynamic>.from(value);
  }

  static Map<String, String> _readHeaders(
    Object? value, {
    required String fieldName,
  }) {
    if (value == null) {
      return {};
    }
    if (value is! Map) {
      throw FormatException('$fieldName must be an object.');
    }
    if (value.length > 20) {
      throw FormatException('$fieldName may contain at most 20 headers.');
    }

    final headers = <String, String>{};
    for (final entry in value.entries) {
      final name = entry.key.toString().trim();
      final headerValue = entry.value;
      validateHeader(name, headerValue?.toString() ?? '', fieldName: fieldName);
      headers[name] = headerValue.toString().trim();
    }
    return headers;
  }

  static const Set<String> _reservedHeaders = {
    'host',
    'content-type',
    'content-length',
    'connection',
    'transfer-encoding',
    'user-agent',
    'x-device-id',
    'x-txtflow-event',
  };

  static final RegExp _headerNamePattern = RegExp(r'^[A-Za-z0-9-]+$');

  static void validateHeader(
    String name,
    String value, {
    String fieldName = 'headers',
  }) {
    if (name.isEmpty ||
        name.length > 64 ||
        !_headerNamePattern.hasMatch(name)) {
      throw FormatException('$fieldName contains an invalid header name.');
    }
    if (_reservedHeaders.contains(name.toLowerCase())) {
      throw FormatException('$fieldName may not override the $name header.');
    }
    if (value.isEmpty || value.length > 4096) {
      throw FormatException('$fieldName contains an invalid header value.');
    }
    if (value.contains('\r') || value.contains('\n')) {
      throw FormatException('$fieldName contains an invalid header value.');
    }
  }
}
