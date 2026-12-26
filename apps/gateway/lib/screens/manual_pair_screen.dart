import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/constants.dart';
import '../core/theme.dart';
import '../models/pairing_payload.dart';
import '../providers/gateway_provider.dart';

class ManualPairScreen extends StatefulWidget {
  const ManualPairScreen({super.key});

  @override
  State<ManualPairScreen> createState() => _ManualPairScreenState();
}

class _ManualPairScreenState extends State<ManualPairScreen> {
  late final TextEditingController _server;
  final _code = TextEditingController();
  String? _error;
  bool _submitting = false;

  @override
  void initState() {
    super.initState();
    final provider = context.read<GatewayProvider>();
    final lastServer = provider.settings.lastServerUrl;
    _server = TextEditingController(
      text: lastServer.isNotEmpty ? lastServer : AppConstants.defaultServerUrl,
    );
  }

  @override
  void dispose() {
    _server.dispose();
    _code.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    setState(() => _error = null);
    final serverError = PairingPayload.validateServer(_server.text);
    if (serverError != null) {
      setState(() => _error = serverError);
      return;
    }
    final code = _code.text.trim().toUpperCase();
    if (code.length < 6) {
      setState(() => _error = 'Enter the pairing code from the dashboard.');
      return;
    }

    setState(() => _submitting = true);
    final provider = context.read<GatewayProvider>();
    final error = await provider.pair(
      PairingPayload(
        serverUrl: PairingPayload.normalizeServer(_server.text),
        code: code,
      ),
    );
    if (!mounted) return;
    setState(() => _submitting = false);
    if (error == null) {
      Navigator.of(context).popUntil((route) => route.isFirst);
    } else {
      setState(() => _error = error);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Enter pairing code')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            Text(
              'Use the short code shown in the dashboard. The code expires after 10 minutes.',
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                color: AppTheme.textSecondary,
                height: 1.5,
              ),
            ),
            const SizedBox(height: 24),
            TextField(
              controller: _server,
              keyboardType: TextInputType.url,
              autocorrect: false,
              decoration: const InputDecoration(
                labelText: 'Server URL',
                hintText: 'https://your-txtflow.example',
                helperText: 'Your self-hosted TxtFlow server URL.',
              ),
            ),
            const SizedBox(height: 16),
            TextField(
              controller: _code,
              textCapitalization: TextCapitalization.characters,
              autocorrect: false,
              decoration: const InputDecoration(
                labelText: 'Pairing code',
                hintText: 'ABCD-EFGH',
              ),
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
                  style: const TextStyle(color: AppTheme.danger, height: 1.4),
                ),
              ),
            ],
            const SizedBox(height: 24),
            FilledButton(
              onPressed: _submitting ? null : _submit,
              child: _submitting
                  ? const SizedBox(
                      width: 20,
                      height: 20,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: Colors.white,
                      ),
                    )
                  : const Text('Connect this phone'),
            ),
          ],
        ),
      ),
    );
  }
}
