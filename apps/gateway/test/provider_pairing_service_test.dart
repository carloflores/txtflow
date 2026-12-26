import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:txtflow_gateway/models/provider_connection.dart';
import 'package:txtflow_gateway/services/provider_pairing_service.dart';

void main() {
  final payload = ProviderQrPayload.parse(
    'txtflow://connect/v1?server=https%3A%2F%2Fapi.vetops.example&code=one-time-code',
  );

  Map<String, dynamic> manifestJson() => {
    'protocolVersion': 1,
    'connectionId': 'conn_1',
    'provider': {'id': 'vetops', 'name': 'VetOps'},
    'gateway': {
      'url': 'https://api.vetops.example/txtflow/v1/gateway/conn_1',
      'headers': {'Authorization': 'Bearer secret'},
    },
  };

  test('posts the pairing request and returns a validated manifest', () async {
    late http.Request captured;
    final client = MockClient((request) async {
      captured = request;
      return http.Response(jsonEncode(manifestJson()), 201);
    });
    final service = ProviderPairingService(client: client);

    final manifest = await service.exchange(
      payload,
      deviceId: 'device_1',
      deviceName: 'Front desk phone',
      appVersion: '1.4.0',
      deviceInfo: {'manufacturer': 'Google', 'model': 'Pixel 8'},
    );

    expect(captured.method, 'POST');
    expect(
      captured.url.toString(),
      'https://api.vetops.example/txtflow/v1/pair',
    );
    final body = jsonDecode(captured.body) as Map<String, dynamic>;
    expect(body['protocolVersion'], 1);
    expect(body['code'], 'one-time-code');
    expect(body['device']['id'], 'device_1');
    expect(body['device']['name'], 'Front desk phone');
    expect(body['device']['model'], 'Pixel 8');
    expect(manifest.connectionId, 'conn_1');
    expect(manifest.providerName, 'VetOps');
    expect(manifest.gatewayHeaders['Authorization'], 'Bearer secret');
  });

  test('turns an expired code response into a user-facing error', () async {
    final client = MockClient(
      (_) async =>
          http.Response(jsonEncode({'message': 'Pairing code expired'}), 410),
    );
    final service = ProviderPairingService(client: client);

    await expectLater(
      service.exchange(
        payload,
        deviceId: 'device_1',
        deviceName: 'Phone',
        appVersion: '1.4.0',
      ),
      throwsA(
        isA<ProviderPairingException>().having(
          (error) => error.message,
          'message',
          'Pairing code expired',
        ),
      ),
    );
  });

  test('rejects an invalid manifest returned by a provider', () async {
    final client = MockClient(
      (_) async => http.Response(
        jsonEncode(manifestJson()..['protocolVersion'] = 99),
        200,
      ),
    );
    final service = ProviderPairingService(client: client);

    await expectLater(
      service.exchange(
        payload,
        deviceId: 'device_1',
        deviceName: 'Phone',
        appVersion: '1.4.0',
      ),
      throwsA(
        isA<ProviderPairingException>().having(
          (error) => error.message,
          'message',
          contains('invalid connection'),
        ),
      ),
    );
  });
}
