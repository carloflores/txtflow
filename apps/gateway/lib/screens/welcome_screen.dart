import 'package:flutter/material.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:provider/provider.dart';

import '../core/theme.dart';
import '../models/pairing_payload.dart';
import '../models/provider_connection.dart';
import '../providers/gateway_provider.dart';
import 'manual_pair_screen.dart';
import 'qr_scanner_screen.dart';

class WelcomeScreen extends StatefulWidget {
  const WelcomeScreen({super.key});

  @override
  State<WelcomeScreen> createState() => _WelcomeScreenState();
}

class _WelcomeScreenState extends State<WelcomeScreen> {
  String? _error;

  Future<void> _scan() async {
    setState(() => _error = null);
    final camera = await Permission.camera.request();
    if (!camera.isGranted) {
      setState(
        () => _error = 'Camera permission is needed to scan the pairing code.',
      );
      return;
    }
    if (!mounted) return;
    final raw = await Navigator.of(
      context,
    ).push<String>(MaterialPageRoute(builder: (_) => const QrScannerScreen()));
    if (raw == null) return;
    final providerPayload = ProviderQrPayload.tryParse(raw);
    if (providerPayload != null) {
      await _pairProvider(providerPayload);
      return;
    }
    final payload = PairingPayload.parse(raw);
    if (payload != null) {
      await _pair(payload);
    }
  }

  Future<void> _pairProvider(ProviderQrPayload payload) async {
    final host = payload.displayHost;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Connect to this provider?'),
        content: Text(
          'Only continue if you created this pairing code in the provider app '
          'for this phone.\n\nProvider host: $host',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(true),
            child: const Text('Connect'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;

    final provider = context.read<GatewayProvider>();
    final error = await provider.pairWithProvider(payload);
    if (!mounted) return;
    if (error != null) {
      setState(() => _error = error);
    }
  }

  Future<void> _pair(PairingPayload payload) async {
    final host = Uri.tryParse(payload.serverUrl)?.host ?? payload.serverUrl;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Connect to this server?'),
        content: Text(
          'Only continue if you created this pairing code in the TxtFlow '
          'dashboard.\n\nServer: $host\nCode: ${payload.code}',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(true),
            child: const Text('Connect'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;

    final provider = context.read<GatewayProvider>();
    final error = await provider.pair(payload);
    if (!mounted) return;
    if (error != null) {
      setState(() => _error = error);
    }
  }

  Future<void> _manual() async {
    setState(() => _error = null);
    final payload = await Navigator.of(context).push<PairingPayload>(
      MaterialPageRoute(builder: (_) => const ManualPairScreen()),
    );
    if (payload != null) {
      await _pair(payload);
    }
  }

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<GatewayProvider>();
    final busy = provider.pairing;

    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 520),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Image.asset('assets/images/logo.png', width: 76, height: 76),
                  const SizedBox(height: 24),
                  Text(
                    'Connect this phone',
                    style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                      fontWeight: FontWeight.w700,
                      letterSpacing: -0.8,
                    ),
                  ),
                  const SizedBox(height: 10),
                  Text(
                    'Scan the QR code from your TxtFlow dashboard or a connected provider app. '
                    'One app, one pairing, then messages flow through your SIM.',
                    style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                      color: AppTheme.textSecondary,
                      height: 1.5,
                    ),
                  ),
                  const SizedBox(height: 28),
                  if (busy) ...[
                    const LinearProgressIndicator(),
                    const SizedBox(height: 16),
                  ],
                  FilledButton.icon(
                    onPressed: busy ? null : _scan,
                    icon: const Icon(Icons.qr_code_scanner_rounded),
                    label: const Text('Scan pairing QR'),
                  ),
                  const SizedBox(height: 12),
                  OutlinedButton(
                    onPressed: busy ? null : _manual,
                    child: const Text('Enter a code manually'),
                  ),
                  if (_error != null) ...[
                    const SizedBox(height: 16),
                    Container(
                      padding: const EdgeInsets.all(14),
                      decoration: BoxDecoration(
                        color: const Color(0xFFFFE4E1),
                        borderRadius: BorderRadius.circular(14),
                        border: Border.all(color: const Color(0xFFFFC9C4)),
                      ),
                      child: Text(
                        _error!,
                        style: const TextStyle(
                          color: AppTheme.danger,
                          height: 1.4,
                        ),
                      ),
                    ),
                  ],
                  const SizedBox(height: 32),
                  const _HowItWorks(),
                  const SizedBox(height: 28),
                  Text(
                    'TxtFlow Gateway ${provider.appVersion}',
                    textAlign: TextAlign.center,
                    style: Theme.of(context).textTheme.bodySmall?.copyWith(
                      color: AppTheme.textSecondary,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _HowItWorks extends StatelessWidget {
  const _HowItWorks();

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'How pairing works',
              style: Theme.of(
                context,
              ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 14),
            const _Step(
              number: '1',
              title: 'Create a pairing code',
              text:
                  'In the dashboard, open Connect phone. A QR and a short code appear.',
            ),
            const SizedBox(height: 12),
            const _Step(
              number: '2',
              title: 'Scan or enter it here',
              text:
                  'Use the QR on another screen, or type the short code on this phone.',
            ),
            const SizedBox(height: 12),
            const _Step(
              number: '3',
              title: 'Grant permissions',
              text:
                  'SMS send/receive, phone/SIM access, and notifications. No default-SMS role.',
            ),
          ],
        ),
      ),
    );
  }
}

class _Step extends StatelessWidget {
  const _Step({required this.number, required this.title, required this.text});

  final String number;
  final String title;
  final String text;

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          width: 28,
          height: 28,
          decoration: const BoxDecoration(
            color: AppTheme.primary,
            shape: BoxShape.circle,
          ),
          alignment: Alignment.center,
          child: Text(
            number,
            style: const TextStyle(
              color: Colors.white,
              fontWeight: FontWeight.w700,
            ),
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(title, style: const TextStyle(fontWeight: FontWeight.w600)),
              const SizedBox(height: 2),
              Text(
                text,
                style: const TextStyle(
                  color: AppTheme.textSecondary,
                  height: 1.4,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}
