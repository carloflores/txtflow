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
      // A hosted pairing link: https://host/pair/CODE
      final segments = uri.pathSegments;
      if (segments.length >= 2 && segments[0] == 'pair') {
        final server = '${uri.scheme}://${uri.authority}';
        return PairingPayload(serverUrl: server, code: segments[1].toUpperCase());
      }
      return null;
    }

    if (uri != null && uri.scheme == 'txtflow' && uri.host == 'pair') {
      final server = uri.queryParameters['server']?.trim() ?? '';
      final code = uri.queryParameters['code']?.trim() ?? '';
      if (server.isEmpty || code.isEmpty) return null;
      return PairingPayload(serverUrl: normalizeServer(server), code: code.toUpperCase());
    }

    return null;
  }

  static String normalizeServer(String value) {
    var server = value.trim().replaceAll(RegExp(r'/+$'), '');
    if (!server.startsWith('http://') && !server.startsWith('https://')) {
      server = 'https://$server';
    }
    return server;
  }

  static String? validateServer(String value) {
    final server = normalizeServer(value);
    final uri = Uri.tryParse(server);
    if (uri == null || !(uri.scheme == 'http' || uri.scheme == 'https') || uri.host.isEmpty) {
      return 'Enter a valid server URL.';
    }
    return null;
  }
}
