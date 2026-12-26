import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:txtflow_gateway/models/provider_connection.dart';
import 'package:txtflow_gateway/services/api_client.dart';

void main() {
  test(
    'provider connection uses provider runtime endpoints and headers',
    () async {
      final requests = <http.Request>[];
      final client = MockClient((request) async {
        requests.add(request);
        if (request.url.path.endsWith('/messages')) {
          return http.Response(
            jsonEncode([
              {'id': 'msg_1', 'address': '+639171234567', 'body': 'Hello'},
            ]),
            200,
            headers: {'content-type': 'application/json'},
          );
        }
        if (request.url.path.endsWith('/health-check')) {
          return http.Response('{"ok":true}', 200);
        }
        return http.Response('{"ok":true}', 200);
      });
      final api = ApiClient(
        'https://api.vetops.example/txtflow/v1/gateway/conn_1',
        '',
        mode: ConnectionMode.providerV1,
        deviceId: 'conn_1',
        headers: {'Authorization': 'Bearer device-secret'},
        capabilities: {
          ProviderCapability.healthCheck,
          ProviderCapability.heartbeat,
        },
        whitelist: ['+639171234567'],
        webhookUrl: 'https://api.vetops.example/txtflow/v1/webhook/conn_1',
        webhookHeaders: {'X-Webhook-Token': 'webhook-secret'},
        client: client,
      );

      await api.checkProviderHealth();
      await api.sendProviderHeartbeat({'serviceRunning': true});
      final messages = await api.claimMessages();
      await api.reportStatus('msg_1', status: 'delivered');
      await api.postInbound(
        address: '+639171234567',
        body: 'Confirmed',
        timestamp: 1700000000000,
        externalId: 'inbound_1',
      );
      await api.sendWebhookEvent(
        eventType: 'message.received',
        description: 'Received SMS',
        message: {'id': 'inbound_1', 'body': 'Confirmed'},
      );

      final paths = requests
          .map((request) => '${request.method} ${request.url.path}')
          .toList();
      expect(
        paths,
        containsAll([
          'GET /txtflow/v1/gateway/conn_1/health-check',
          'POST /txtflow/v1/gateway/conn_1/heartbeat',
          'GET /txtflow/v1/gateway/conn_1/messages',
          'POST /txtflow/v1/gateway/conn_1/message/status',
          'POST /txtflow/v1/gateway/conn_1/inbound',
          'POST /txtflow/v1/webhook/conn_1',
        ]),
      );
      expect(messages.single.id, 'msg_1');

      for (final request in requests.where(
        (r) => r.url.path.contains('/gateway/'),
      )) {
        expect(request.headers['authorization'], 'Bearer device-secret');
        expect(request.headers['x-device-id'], 'conn_1');
      }

      final status = requests.firstWhere(
        (r) => r.url.path.endsWith('/message/status'),
      );
      expect(jsonDecode(status.body), {'id': 'msg_1', 'status': 'delivered'});

      final inbound = requests.firstWhere(
        (r) => r.url.path.endsWith('/inbound'),
      );
      final inboundBody = jsonDecode(inbound.body) as Map<String, dynamic>;
      expect(inboundBody['id'], 'inbound_1');
      expect(inboundBody['from'], '+639171234567');
      expect(inboundBody['receivedAt'], '2023-11-14T22:13:20.000Z');

      final webhook = requests.firstWhere(
        (r) => r.url.path.contains('/webhook/'),
      );
      expect(webhook.headers['x-webhook-token'], 'webhook-secret');
      expect(webhook.headers['x-txtflow-event'], 'message.received');
      final webhookBody = jsonDecode(webhook.body) as Map<String, dynamic>;
      expect(webhookBody['type'], 'message.received');
      expect(webhookBody['device']['id'], 'conn_1');

      expect(api.isSenderAllowed('+63 917 123 4567'), isTrue);
      expect(api.isSenderAllowed('+639171234567'), isTrue);
      expect(api.isSenderAllowed('09171234567'), isTrue);
      expect(api.isSenderAllowed('+639991111111'), isFalse);
    },
  );

  test('platform token is still sent as a bearer token', () async {
    late http.Request captured;
    final client = MockClient((request) async {
      captured = request;
      return http.Response('[]', 200);
    });
    final api = ApiClient(
      'https://sms.example.com',
      'tfd_device_token',
      deviceId: 'device_1',
      client: client,
    );

    await api.claimMessages();

    expect(captured.url.path, '/device/v1/messages');
    expect(captured.headers['authorization'], 'Bearer tfd_device_token');
    expect(captured.headers.containsKey('x-device-id'), isFalse);
  });

  test('403 is treated as an unauthorized connection', () {
    final error = ApiException('Revoked', statusCode: 403);
    expect(error.isUnauthorized, isTrue);
  });
}
