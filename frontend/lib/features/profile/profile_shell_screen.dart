import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';
import 'package:saathi/core/storage/local_db.dart';
import 'package:saathi/core/storage/local_prefs.dart';
import 'package:saathi/core/theme/app_colors.dart';
import 'package:saathi/core/theme/app_spacing.dart';
import 'package:saathi/features/home/home_provider.dart';
import 'package:saathi/l10n/app_localizations.dart';
import 'package:saathi/shared/widgets/saathi_button.dart';
import 'package:saathi/shared/widgets/saathi_card.dart';
import 'package:saathi/shared/widgets/status_badge.dart';

class ProfileShellScreen extends ConsumerWidget {
  const ProfileShellScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final selectedLang = ref.watch(languageProvider);
    final isWebMem = ref.watch(localDatabaseProvider).isInMemoryWebStore;

    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.navProfile),
        actions: [
          IconButton(
            tooltip: 'Settings',
            onPressed: () => context.push('/settings'),
            icon: const Icon(LucideIcons.settings, size: 20),
          ),
        ],
      ),
      body: ListView(
        padding: AppSpacing.screenPadding,
        children: [
          SaathiCard(
            child: Row(
              children: [
                CircleAvatar(
                  radius: 26,
                  backgroundColor: AppColors.primaryNavy,
                  child: const Text(
                    'RK',
                    style: TextStyle(
                      color: Colors.white,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
                const SizedBox(width: AppSpacing.md),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Ramesh Kumar',
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      Text(
                        'Age 32 • Delivery partner • Mumbai',
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                    ],
                  ),
                ),
                const StatusBadge(label: 'Demo', tone: StatusTone.info),
              ],
            ),
          ),
          const SizedBox(height: AppSpacing.lg),
          Text(
            l10n.languageSetting,
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: AppSpacing.sm),
          SaathiCard(
            child: Column(
              children: SaathiLanguage.values.map((lang) {
                final active = lang == selectedLang;
                return ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: Icon(
                    active ? LucideIcons.circleCheck : LucideIcons.circle,
                    color: active
                        ? AppColors.primaryBlue
                        : AppColors.textSecondary,
                  ),
                  title: Text(lang.nativeLabel),
                  onTap: () =>
                      ref.read(languageProvider.notifier).setLanguage(lang),
                );
              }).toList(),
            ),
          ),
          const SizedBox(height: AppSpacing.lg),
          SaathiCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Local Storage Mode',
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                const SizedBox(height: AppSpacing.xs),
                Text(
                  isWebMem
                      ? 'Chrome Web: In-Memory Development Store (resets on page reload).'
                      : 'Native SQLite (sqflite) + SharedPreferences persistent cache.',
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ],
            ),
          ),
          const SizedBox(height: AppSpacing.lg),
          SaathiButton(
            label: l10n.resetDemoButton,
            icon: LucideIcons.rotateCcw,
            variant: SaathiButtonVariant.secondary,
            onPressed: () async {
              await ref.read(homeDashboardProvider.notifier).resetDemo();
              if (context.mounted) {
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(
                    content: Text(
                      'Demo data restored to Ramesh Kumar baseline.',
                    ),
                  ),
                );
              }
            },
          ),
        ],
      ),
    );
  }
}
