import 'package:flutter_test/flutter_test.dart';
import 'package:txtflow_gateway/models/provider_connection.dart';

void main() {
  group('ProviderQrPayload', () {
    test('parses a versioned provider QR code', () {
      final payload = ProviderQrPayload.parse(
        'txtflow://connect/v1?server=https%3A%2F%2Fapi.vetops.example%2F&code=abc123',
      );

      expect(payload.serverUrl, 'https://api.vetops.example');
      expect(payload.code, 'abc123');
      expect(
        payload.pairingEndpoint,
        'https://api.vetops.example/txtflow/v1/pair',
      );
      expect(payload.displayHost, 'api.vetops.example');
    });

    test('clears a path suffix only by dropping trailing slashes', () {
      final payload = ProviderQrPayload.parse(
        'txtflow://connect/v1?server=https%3A%2F%2Fapi.vetops.example%2Fbase%2F&code=code',
      );

      expect(payload.serverUrl, 'https://api.vetops.example/base');
      expect(
        payload.pairingEndpoint,
        'https://api.vetops.example/base/txtflow/v1/pair',
      );
    });

    test('returns null for legacy JSON QR codes', () {
      expect(
        ProviderQrPayload.tryParse(
          '{"app":"txtflow","gateway":{"url":"https://example.com"}}',
        ),
        isNull,
      );
    });

    test('rejects insecure remote servers', () {
      expect(
        () => ProviderQrPayload.parse(
          'txtflow://connect/v1?server=http%3A%2F%2Fapi.vetops.example&code=abc',
        ),
        throwsFormatException,
      );
    });

    test('rejects missing code, wrong protocol path, and credentials in URL', () {
      expect(
        () => ProviderQrPayload.parse(
          'txtflow://connect/v1?server=https%3A%2F%2Fapi.vetops.example',
        ),
        throwsFormatException,
      );
      expect(
        () => ProviderQrPayload.parse(
          'txtflow://connect/v2?server=https%3A%2F%2Fapi.vetops.example&code=abc',
        ),
        throwsFormatException,
      );
      expect(
        () => ProviderQrPayload.parse(
          'txtflow://connect/v1?server=https%3A%2F%2Fuser%3Apass%40api.vetops.example&code=abc',
        ),
        throwsFormatException,
      );
    });
  });

  group('ProviderManifest', () {
    Map<String, dynamic> validJson() => {
      'protocolVersion': 1,
      'connectionId': 'conn_123',
      'provider': {'id': 'vetops', 'name': 'VetOps'},
      'gateway': {
        'url': 'https://api.vetops.example/txtflow/v1/gateway/conn_123',
        'headers': {'Authorization': 'Bearer device-secret'},
      },
      'webhook': {
        'url': 'https://api.vetops.example/txtflow/v1/webhook/conn_123',
        'headers': {'X-Webhook-Token': 'webhook-secret'},
      },
      'settings': {
        'pollingIntervalMinutes': 10,
        'whitelist': ['+639171234567', ' +639181111111 '],
      },
      'capabilities': ['healthCheck', 'heartbeat', 'futureCapability'],
    };

    test('parses a valid manifest', () {
      final manifest = ProviderManifest.fromJson(validJson());

      expect(manifest.protocolVersion, 1);
      expect(manifest.connectionId, 'conn_123');
      expect(manifest.providerId, 'vetops');
      expect(manifest.providerName, 'VetOps');
      expect(
        manifest.gatewayUrl,
        'https://api.vetops.example/txtflow/v1/gateway/conn_123',
      );
      expect(manifest.gatewayHeaders['Authorization'], 'Bearer device-secret');
      expect(manifest.webhookHeaders['X-Webhook-Token'], 'webhook-secret');
      expect(manifest.pollingIntervalMinutes, 10);
      expect(manifest.whitelist, ['+639171234567', '+639181111111']);
      expect(manifest.capabilities, {
        ProviderCapability.healthCheck,
        ProviderCapability.heartbeat,
      });
      expect(manifest.hasCapability(ProviderCapability.heartbeat), isTrue);
    });

    test('allows a manifest without webhook, settings, or headers', () {
      final json = validJson()
        ..remove('webhook')
        ..remove('settings')
        ..remove('capabilities');
      (json['gateway'] as Map<String, dynamic>).remove('headers');

      final manifest = ProviderManifest.fromJson(json);

      expect(manifest.webhookUrl, isNull);
      expect(manifest.gatewayHeaders, isEmpty);
      expect(manifest.webhookHeaders, isEmpty);
      expect(manifest.pollingIntervalMinutes, isNull);
      expect(manifest.whitelist, isNull);
      expect(manifest.capabilities, isEmpty);
    });

    test('rejects unsupported protocol versions', () {
      final json = validJson()..['protocolVersion'] = 2;
      expect(
        () => ProviderManifest.fromJson(json),
        throwsA(
          isA<FormatException>().having(
            (error) => error.message,
            'message',
            contains('Unsupported provider protocol version'),
          ),
        ),
      );
    });

    test('rejects insecure and credentialed URLs', () {
      final insecure = validJson();
      (insecure['gateway'] as Map<String, dynamic>)['url'] =
          'http://api.vetops.example/gateway';
      expect(() => ProviderManifest.fromJson(insecure), throwsFormatException);

      final credentialed = validJson();
      (credentialed['gateway'] as Map<String, dynamic>)['url'] =
          'https://user:pass@api.vetops.example/gateway';
      expect(
        () => ProviderManifest.fromJson(credentialed),
        throwsFormatException,
      );
    });

    test('rejects reserved headers and invalid polling intervals', () {
      final reserved = validJson();
      (reserved['gateway'] as Map<String, dynamic>)['headers'] = {
        'Content-Type': 'text/plain',
      };
      expect(() => ProviderManifest.fromJson(reserved), throwsFormatException);

      final badInterval = validJson();
      (badInterval['settings']
              as Map<String, dynamic>)['pollingIntervalMinutes'] =
          1;
      expect(
        () => ProviderManifest.fromJson(badInterval),
        throwsFormatException,
      );
    });
  });
}
