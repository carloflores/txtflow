import 'package:flutter/foundation.dart';

@immutable
class PairingPayload {
  const PairingPayload({required this.serverUrl, required this.code});

  final String serverUrl;
  final String code;

  static PairingPayload? parse(String raw) {
    final value = raw.trim();
    if (value.isEmpty) return null;

    final uri = Uri.tryParse(value);
    if (uri != null && (uri.scheme == 'http' || uri.scheme == 'https')) {
      if (!isAllowedServerUri(uri)) return null;
      // A pairing link: https://host/pair/CODE
      final segments = uri.pathSegments;
      if (segments.length >= 2 && segments[0] == 'pair') {
        final server = '${uri.scheme}://${uri.authority}';
        return PairingPayload(
          serverUrl: server,
          code: segments[1].toUpperCase(),
        );
      }
      return null;
    }

    if (uri != null && uri.scheme == 'txtflow' && uri.host == 'pair') {
      final server = normalizeServer(
        uri.queryParameters['server']?.trim() ?? '',
      );
      final code = uri.queryParameters['code']?.trim() ?? '';
      if (server.isEmpty || code.isEmpty || validateServer(server) != null) {
        return null;
      }
      return PairingPayload(serverUrl: server, code: code.toUpperCase());
    }

    return null;
  }

  static String normalizeServer(String value) {
    var server = value.trim().replaceAll(RegExp(r'/+$'), '');
    final hasScheme = RegExp(r'^[a-zA-Z][a-zA-Z0-9+.-]*://').hasMatch(server);
    if (!hasScheme) {
      server = 'https://$server';
    }
    return server;
  }

  static bool isAllowedServerUri(Uri uri) {
    if (uri.host.isEmpty || uri.userInfo.isNotEmpty) return false;
    if (uri.scheme == 'https') return true;
    if (uri.scheme != 'http') return false;
    if (!kDebugMode) return false;
    final host = uri.host.toLowerCase();
    return host == 'localhost' ||
        host == '127.0.0.1' ||
        host == '::1' ||
        host == '10.0.2.2';
  }

  static bool isAllowedServerUrl(String value) {
    final uri = Uri.tryParse(value);
    return uri != null && isAllowedServerUri(uri);
  }

  static String? validateServer(String value) {
    final server = normalizeServer(value);
    final uri = Uri.tryParse(server);
    if (uri == null || uri.host.isEmpty || uri.userInfo.isNotEmpty) {
      return 'Enter a valid server URL.';
    }
    if (uri.scheme != 'https' && uri.scheme != 'http') {
      return 'Enter a valid server URL.';
    }
    if (!isAllowedServerUri(uri)) {
      return 'Use an HTTPS server URL. HTTP is only allowed for local development.';
    }
    return null;
  }
}
