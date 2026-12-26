import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/constants.dart';
import '../core/theme.dart';
import '../providers/gateway_provider.dart';
import '../widgets/permission_row.dart';
import 'logs_screen.dart';

class GatewayScreen extends StatelessWidget {
  const GatewayScreen({super.key});

  Future<void> _confirmUnpair(BuildContext context) async {
    final provider = context.read<GatewayProvider>();
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Unpair this phone?'),
        content: const Text(
          'The device token will be removed from this phone. Queued messages stay '
          'on the server and can be sent by another device.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Unpair'),
          ),
        ],
      ),
    );
    if (confirmed == true) {
      await provider.unpair();
    }
  }

  void _showAbout(BuildContext context, GatewayProvider provider) {
    showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('About TxtFlow Gateway'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _AboutLine('Version', provider.appVersion),
            _AboutLine(
              'Mode',
              provider.isProviderConnection
                  ? 'Provider connection'
                  : 'TxtFlow platform',
            ),
            _AboutLine('Device', provider.deviceName),
            _AboutLine('Server', provider.serverHost ?? 'Not paired'),
            _AboutLine(
              'Device ID',
              provider.credentials?.deviceId ?? 'Not paired',
            ),
            const SizedBox(height: 12),
            Text(
              provider.isProviderConnection
                  ? 'Apache-2.0. The gateway is paired with an external provider and '
                        'sends SMS through your own SIM.'
                  : 'Apache-2.0. The gateway pairs once, syncs configuration from the server, '
                        'and sends SMS through your own SIM.',
              style: const TextStyle(
                color: AppTheme.textSecondary,
                height: 1.4,
              ),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Close'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<GatewayProvider>();
    final config = provider.config;
    final smsGranted = provider.permissions['sendSms'] ?? false;
    final phoneGranted = provider.permissions['phoneState'] ?? false;
    final notificationsGranted = provider.permissions['notifications'] ?? false;
    final batteryGranted = provider.permissions['batteryOptimization'] ?? false;
    final polling =
        config?.pollingIntervalMinutes ?? AppConstants.minimumBackgroundMinutes;
    final logs = provider.logs.take(5).toList();

    return Scaffold(
      appBar: AppBar(
        title: const Text('TxtFlow Gateway'),
        actions: [
          PopupMenuButton<String>(
            onSelected: (value) {
              switch (value) {
                case 'logs':
                  Navigator.of(
                    context,
                  ).push(MaterialPageRoute(builder: (_) => const LogsScreen()));
                  break;
                case 'dashboard':
                  if (!provider.isProviderConnection) provider.openDashboard();
                  break;
                case 'docs':
                  if (!provider.isProviderConnection) provider.openDocs();
                  break;
                case 'settings':
                  provider.openAppSettings();
                  break;
                case 'about':
                  _showAbout(context, provider);
                  break;
                case 'unpair':
                  _confirmUnpair(context);
                  break;
              }
            },
            itemBuilder: (context) => [
              const PopupMenuItem(value: 'logs', child: Text('Activity logs')),
              if (!provider.isProviderConnection) ...const [
                PopupMenuItem(
                  value: 'dashboard',
                  child: Text('Open dashboard'),
                ),
                PopupMenuItem(value: 'docs', child: Text('Documentation')),
              ],
              const PopupMenuItem(
                value: 'settings',
                child: Text('Android app settings'),
              ),
              const PopupMenuItem(value: 'about', child: Text('About')),
              const PopupMenuDivider(),
              const PopupMenuItem(
                value: 'unpair',
                child: Text('Unpair this phone'),
              ),
            ],
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () => provider.checkNow(),
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 32),
          children: [
            if (provider.error != null) ...[
              _ErrorBanner(message: provider.error!),
              const SizedBox(height: 12),
            ],
            _ConnectionCard(provider: provider),
            const SizedBox(height: 12),
            _ServiceCard(provider: provider, polling: polling),
            const SizedBox(height: 12),
            Card(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(16, 16, 16, 12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const _SectionTitle(
                      title: 'Permissions',
                      subtitle:
                          'Everything the gateway needs to stay reliable.',
                    ),
                    const SizedBox(height: 8),
                    PermissionRow(
                      icon: Icons.sms_rounded,
                      title: 'SMS send and receive',
                      subtitle:
                          'No default-SMS role. Your normal messaging app stays in place.',
                      granted: smsGranted,
                      onGrant: () => provider.requestPermission('sms'),
                    ),
                    PermissionRow(
                      icon: Icons.sim_card_rounded,
                      title: 'Phone and SIM access',
                      subtitle:
                          'Read the SIM list and the phone number for the sender.',
                      granted: phoneGranted,
                      onGrant: () => provider.requestPermission('phone'),
                    ),
                    PermissionRow(
                      icon: Icons.notifications_rounded,
                      title: 'Notifications',
                      subtitle: 'Show an alert for each incoming SMS.',
                      granted: notificationsGranted,
                      onGrant: () =>
                          provider.requestPermission('notifications'),
                    ),
                    PermissionRow(
                      icon: Icons.battery_saver_rounded,
                      title: 'Background reliability',
                      subtitle:
                          'Exempt TxtFlow from battery restrictions so background checks are not delayed.',
                      granted: batteryGranted,
                      onGrant: () => provider.requestPermission('battery'),
                      grantLabel: 'Open',
                    ),
                    const Divider(height: 20),
                    SwitchListTile(
                      contentPadding: EdgeInsets.zero,
                      value: provider.notificationsEnabled,
                      onChanged: provider.setNotificationsEnabled,
                      title: const Text('Incoming SMS alerts'),
                      subtitle: const Text(
                        'Only affects notifications on this phone.',
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
            _SimCard(provider: provider, phoneGranted: phoneGranted),
            const SizedBox(height: 12),
            Card(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(16, 16, 16, 10),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const Expanded(
                          child: _SectionTitle(
                            title: 'Activity',
                            subtitle: 'Recent gateway events on this phone.',
                          ),
                        ),
                        TextButton(
                          onPressed: () => Navigator.of(context).push(
                            MaterialPageRoute(
                              builder: (_) => const LogsScreen(),
                            ),
                          ),
                          child: const Text('View all'),
                        ),
                      ],
                    ),
                    if (logs.isEmpty)
                      const Padding(
                        padding: EdgeInsets.symmetric(vertical: 12),
                        child: Text(
                          'No activity yet.',
                          style: TextStyle(color: AppTheme.textSecondary),
                        ),
                      )
                    else
                      ...logs.map(
                        (log) => Padding(
                          padding: const EdgeInsets.symmetric(vertical: 6),
                          child: Text(
                            log,
                            style: const TextStyle(
                              fontSize: 12,
                              color: AppTheme.textSecondary,
                              height: 1.4,
                            ),
                          ),
                        ),
                      ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 20),
            Center(
              child: Text(
                'TxtFlow Gateway ${provider.appVersion}',
                style: const TextStyle(
                  color: AppTheme.textSecondary,
                  fontSize: 12,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _ConnectionCard extends StatelessWidget {
  const _ConnectionCard({required this.provider});

  final GatewayProvider provider;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const _StatusDot(color: AppTheme.success),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        provider.deviceName,
                        style: const TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      Text(
                        provider.credentials?.workspaceName ?? 'Connected',
                        style: const TextStyle(color: AppTheme.textSecondary),
                      ),
                    ],
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 10,
                    vertical: 5,
                  ),
                  decoration: BoxDecoration(
                    color: const Color(0xFFE8F7EE),
                    borderRadius: BorderRadius.circular(999),
                  ),
                  child: const Text(
                    'Paired',
                    style: TextStyle(
                      color: AppTheme.success,
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),
            Row(
              children: [
                const Icon(
                  Icons.dns_outlined,
                  size: 16,
                  color: AppTheme.textSecondary,
                ),
                const SizedBox(width: 6),
                Expanded(
                  child: Text(
                    provider.serverHost ?? 'Unknown server',
                    style: const TextStyle(
                      color: AppTheme.textSecondary,
                      fontSize: 13,
                    ),
                  ),
                ),
                TextButton(
                  onPressed: provider.openDashboard,
                  child: const Text('Open dashboard'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _ServiceCard extends StatelessWidget {
  const _ServiceCard({required this.provider, required this.polling});

  final GatewayProvider provider;
  final int polling;

  @override
  Widget build(BuildContext context) {
    final lastChecked = provider.lastCheckedAt;
    final lastCheckedLabel = lastChecked == null
        ? 'Not checked yet'
        : 'Last checked ${lastChecked.toIso8601String().substring(11, 16)}';
    return Card(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              value: provider.serviceRunning,
              onChanged: provider.busy ? null : provider.setServiceRunning,
              title: const Text(
                'Gateway service',
                style: TextStyle(fontWeight: FontWeight.w700),
              ),
              subtitle: Text(
                provider.serviceRunning
                    ? 'Active. Android allows background checks about every $polling minutes.'
                    : 'Paused. Messages wait in the server queue.',
              ),
            ),
            const SizedBox(height: 4),
            Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        lastCheckedLabel,
                        style: const TextStyle(
                          color: AppTheme.textSecondary,
                          fontSize: 13,
                        ),
                      ),
                      if (provider.lastCheckMessage != null)
                        Padding(
                          padding: const EdgeInsets.only(top: 2),
                          child: Text(
                            provider.lastCheckMessage!,
                            style: const TextStyle(
                              color: AppTheme.textSecondary,
                              fontSize: 12,
                            ),
                          ),
                        ),
                    ],
                  ),
                ),
                FilledButton.tonal(
                  onPressed: provider.busy ? null : () => provider.checkNow(),
                  style: FilledButton.styleFrom(
                    minimumSize: const Size(0, 42),
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                  ),
                  child: provider.busy
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Text('Check now'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _SimCard extends StatelessWidget {
  const _SimCard({required this.provider, required this.phoneGranted});

  final GatewayProvider provider;
  final bool phoneGranted;

  @override
  Widget build(BuildContext context) {
    final preferred = provider.config?.preferredSimSubscriptionId;
    return Card(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 10),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const _SectionTitle(
              title: 'SIM cards',
              subtitle: 'The sender SIM is selected from the dashboard.',
            ),
            const SizedBox(height: 10),
            if (!phoneGranted)
              const Text(
                'Grant phone permission to list the SIM cards on this phone.',
                style: TextStyle(color: AppTheme.textSecondary),
              )
            else if (provider.sims.isEmpty)
              const Text(
                'No SIM cards reported. Check that the phone has an active SIM.',
                style: TextStyle(color: AppTheme.textSecondary),
              )
            else
              ...provider.sims.map((sim) {
                final selected =
                    preferred != null && sim.subscriptionId == preferred;
                return ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: const Icon(Icons.sim_card_outlined),
                  title: Text(sim.label),
                  subtitle: Text(
                    sim.phoneNumber.isNotEmpty
                        ? sim.phoneNumber
                        : (sim.carrierName.isNotEmpty
                              ? sim.carrierName
                              : 'Carrier unknown'),
                  ),
                  trailing: selected
                      ? const Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(
                              Icons.check_circle_rounded,
                              size: 18,
                              color: AppTheme.success,
                            ),
                            SizedBox(width: 4),
                            Text(
                              'Preferred',
                              style: TextStyle(
                                color: AppTheme.success,
                                fontSize: 12,
                              ),
                            ),
                          ],
                        )
                      : null,
                );
              }),
            Align(
              alignment: Alignment.centerRight,
              child: TextButton(
                onPressed: provider.openDashboard,
                child: const Text('Manage sender SIM'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _SectionTitle extends StatelessWidget {
  const _SectionTitle({required this.title, required this.subtitle});

  final String title;
  final String subtitle;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          title,
          style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
        ),
        const SizedBox(height: 2),
        Text(
          subtitle,
          style: const TextStyle(
            color: AppTheme.textSecondary,
            fontSize: 12,
            height: 1.4,
          ),
        ),
      ],
    );
  }
}

class _ErrorBanner extends StatelessWidget {
  const _ErrorBanner({required this.message});

  final String message;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: const Color(0xFFFFE4E1),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: const Color(0xFFFFC9C4)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(
            Icons.error_outline_rounded,
            color: AppTheme.danger,
            size: 20,
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              message,
              style: const TextStyle(color: AppTheme.danger, height: 1.4),
            ),
          ),
        ],
      ),
    );
  }
}

class _StatusDot extends StatelessWidget {
  const _StatusDot({required this.color});

  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 10,
      height: 10,
      decoration: BoxDecoration(color: color, shape: BoxShape.circle),
    );
  }
}

class _AboutLine extends StatelessWidget {
  const _AboutLine(this.label, this.value);

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 6),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 80,
            child: Text(
              label,
              style: const TextStyle(
                color: AppTheme.textSecondary,
                fontSize: 13,
              ),
            ),
          ),
          Expanded(
            child: Text(
              value,
              style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
            ),
          ),
        ],
      ),
    );
  }
}
