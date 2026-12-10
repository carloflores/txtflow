import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../providers/gateway_provider.dart';
import 'gateway_screen.dart';
import 'welcome_screen.dart';

class RootScreen extends StatelessWidget {
  const RootScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<GatewayProvider>();
    if (!provider.initialized) {
      return const _SplashScreen();
    }
    return AnimatedSwitcher(
      duration: const Duration(milliseconds: 220),
      child: provider.paired
          ? const GatewayScreen(key: ValueKey('gateway'))
          : const WelcomeScreen(key: ValueKey('welcome')),
    );
  }
}

class _SplashScreen extends StatelessWidget {
  const _SplashScreen();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Image.asset('assets/images/logo.png', width: 72, height: 72),
            const SizedBox(height: 18),
            Text(
              'TxtFlow Gateway',
              style: Theme.of(context).textTheme.titleLarge?.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
            ),
            const SizedBox(height: 16),
            const SizedBox(
              width: 24,
              height: 24,
              child: CircularProgressIndicator(strokeWidth: 2),
            ),
          ],
        ),
      ),
    );
  }
}
