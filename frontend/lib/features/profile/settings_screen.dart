import 'package:saathi/core/theme/safar_art.dart';

import '../../shared/push.dart';
import '../../shared/journey.dart';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';
import 'package:saathi/core/config/env_config.dart';
import 'package:saathi/core/storage/local_db.dart';
import 'package:saathi/core/theme/app_colors.dart';
import 'package:saathi/core/theme/app_spacing.dart';
import 'package:saathi/features/home/home_provider.dart';
import 'package:saathi/l10n/app_localizations.dart';
import 'package:saathi/shared/widgets/saathi_card.dart';
import 'package:saathi/shared/widgets/status_badge.dart';

/// Settings screen housing simulation disclosures and developer diagnostics.
class SettingsScreen extends ConsumerWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final dashboard = ref.watch(homeDashboardProvider).valueOrNull;
    final isWebMem = ref.watch(localDatabaseProvider).isInMemoryWebStore;

    return Scaffold(
      appBar: AppBar(
        title: SafarTitle(7, tr(context, 'Settings', 'सेटिंग्स', 'सेटिंग्ज')),
      ),
      body: ListView(
        padding: AppSpacing.screenPadding,
        children: [
          const PushSwitch(),
          SaathiCard(
            backgroundColor: AppColors.warningBg,
            borderColor: AppColors.warning.withValues(alpha: 0.35),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  l10n.safetyNoticeTitle,
                  style: Theme.of(context).textTheme.titleMedium
                      ?.copyWith(color: Theme.of(context).colorScheme.tertiary),
                ),
                const SizedBox(height: AppSpacing.xs),
                Text(
                  l10n.safetyNoticeBody,
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ],
            ),
          ),
          const SizedBox(height: AppSpacing.xl),
          Text(
            tr(context, 'System details', 'सिस्टम विवरण', 'प्रणालीची माहिती'),
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: AppSpacing.sm),
          SaathiCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Icon(
                      LucideIcons.server,
                      size: 18,
                      color: Theme.of(context).colorScheme.primary,
                    ),
                    const SizedBox(width: AppSpacing.sm),
                    Expanded(
                      child: Text(
                        tr(context, 'Connection', 'कनेक्शन', 'जोडणी'),
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: AppSpacing.sm),
                StatusBadge(
                  label: (dashboard?.backendConnected ?? false)
                      ? l10n.backendOnline
                      : l10n.backendOffline,
                  tone: (dashboard?.backendConnected ?? false)
                      ? StatusTone.success
                      : StatusTone.warning,
                ),
                const SizedBox(height: AppSpacing.md),
                Text(
                  'API ${EnvConfig.apiBaseUrl}',
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
                const SizedBox(height: AppSpacing.xs),
                Text(
                  'AI ${dashboard?.aiProviderMode ?? 'unknown'}',
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
                const SizedBox(height: AppSpacing.xs),
                Text(
                  isWebMem
                      ? tr(
                          context,
                          'Browser cache',
                          'ब्राउज़र कैश',
                          'ब्राउझर कॅश',
                        )
                      : tr(
                          context,
                          'Device storage',
                          'डिवाइस पर संग्रह',
                          'डिव्हाइसवर संग्रह',
                        ),
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
