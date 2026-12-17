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
      appBar: AppBar(title: const Text('Settings')),
      body: ListView(
        padding: AppSpacing.screenPadding,
        children: [
          SaathiCard(
            backgroundColor: AppColors.warningBg,
            borderColor: AppColors.warning.withValues(alpha: 0.35),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  l10n.safetyNoticeTitle,
                  style: Theme.of(context).textTheme.titleMedium
                      ?.copyWith(color: AppColors.warning),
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
            'Developer Diagnostics',
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: AppSpacing.sm),
          SaathiCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(
                      LucideIcons.server,
                      size: 18,
                      color: AppColors.primaryNavy,
                    ),
                    const SizedBox(width: AppSpacing.sm),
                    Expanded(
                      child: Text(
                        'Backend Connectivity',
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                    ),
                    StatusBadge(
                      label: (dashboard?.backendConnected ?? false)
                          ? l10n.backendOnline
                          : l10n.backendOffline,
                      tone: (dashboard?.backendConnected ?? false)
                          ? StatusTone.success
                          : StatusTone.warning,
                    ),
                  ],
                ),
                const SizedBox(height: AppSpacing.md),
                Text(
                  'API Base URL: ${EnvConfig.apiBaseUrl}',
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
                const SizedBox(height: AppSpacing.xs),
                Text(
                  'AI Provider Mode: ${dashboard?.aiProviderMode ?? 'unknown'}',
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
                const SizedBox(height: AppSpacing.xs),
                Text(
                  isWebMem
                      ? 'Storage: Chrome In-Memory Development Store'
                      : 'Storage: Native SQLite (sqflite) + SharedPreferences',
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
