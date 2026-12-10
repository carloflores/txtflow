import 'package:flutter_test/flutter_test.dart';
import 'package:txtflow_gateway/models/pairing_payload.dart';

void main() {
  group('PairingPayload', () {
    test('parses a custom scheme payload', () {
      final payload = PairingPayload.parse(
        'txtflow://pair?server=https%3A%2F%2Fapi.example.com&code=abcd-efgh',
      );
      expect(payload, isNotNull);
      expect(payload!.serverUrl, 'https://api.example.com');
      expect(payload.code, 'ABCD-EFGH');
    });

    test('parses a hosted pairing link', () {
      final payload = PairingPayload.parse('https://txtflow.example/pair/ABCD-EFGH');
      expect(payload, isNotNull);
      expect(payload!.serverUrl, 'https://txtflow.example');
      expect(payload.code, 'ABCD-EFGH');
    });

    test('rejects unrelated values', () {
      expect(PairingPayload.parse('https://example.com/hello'), isNull);
      expect(PairingPayload.parse('not a pairing code'), isNull);
    });

    test('normalizes a server URL', () {
      expect(PairingPayload.normalizeServer('example.com/'), 'https://example.com');
      expect(PairingPayload.validateServer('http://10.0.2.2:8000'), isNull);
    });
  });
}
