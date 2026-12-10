import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/theme.dart';
import '../providers/gateway_provider.dart';

class LogsScreen extends StatelessWidget {
  const LogsScreen({super.key});

  Future<void> _clear(BuildContext context) async {
    final provider = context.read<GatewayProvider>();
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Clear activity logs?'),
        content: const Text('This only removes the local log on this phone.'),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Clear'),
          ),
        ],
      ),
    );
    if (confirmed == true) {
      await provider.clearLogs();
    }
  }

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<GatewayProvider>();
    final logs = provider.logs;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Activity'),
        actions: [
          if (logs.isNotEmpty)
            IconButton(
              tooltip: 'Clear logs',
              onPressed: () => _clear(context),
              icon: const Icon(Icons.delete_outline_rounded),
            ),
        ],
      ),
      body: logs.isEmpty
          ? const Center(
              child: Text(
                'No activity yet.',
                style: TextStyle(color: AppTheme.textSecondary),
              ),
            )
          : ListView.separated(
              padding: const EdgeInsets.all(16),
              itemCount: logs.length,
              separatorBuilder: (_, __) => const Divider(height: 1),
              itemBuilder: (context, index) {
                return Padding(
                  padding: const EdgeInsets.symmetric(vertical: 10),
                  child: Text(
                    logs[index],
                    style: const TextStyle(
                      fontSize: 12,
                      color: AppTheme.textSecondary,
                      height: 1.4,
                    ),
                  ),
                );
              },
            ),
    );
  }
}
