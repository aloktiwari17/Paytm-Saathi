import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';
import 'package:saathi/core/theme/app_colors.dart';
import 'package:saathi/core/theme/app_spacing.dart';
import 'package:saathi/l10n/app_localizations.dart';
import 'package:saathi/shared/widgets/saathi_card.dart';
import 'package:saathi/shared/widgets/status_badge.dart';

class SurakshaShellScreen extends StatelessWidget {
  const SurakshaShellScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(l10n.surakshaModuleTitle)),
      body: ListView(
        padding: AppSpacing.screenPadding,
        children: [
          SaathiCard(
            backgroundColor: AppColors.emergencyBg,
            borderColor: AppColors.emergency.withValues(alpha: 0.35),
            onTap: () => context.push('/emergency'),
            child: Row(
              children: [
                const Icon(LucideIcons.phoneCall, color: AppColors.emergency),
                const SizedBox(width: AppSpacing.md),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        l10n.emergencyBannerTitle,
                        style: Theme.of(context).textTheme.titleMedium
                            ?.copyWith(color: AppColors.emergency),
                      ),
                      Text(
                        l10n.emergencyBannerSubtitle,
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                    ],
                  ),
                ),
                const Icon(
                  LucideIcons.chevronRight,
                  color: AppColors.emergency,
                ),
              ],
            ),
          ),
          const SizedBox(height: AppSpacing.lg),
          SaathiCard(
            onTap: () => context.push('/suraksha/checker'),
            child: Row(
              children: [
                const Icon(
                  LucideIcons.scanSearch,
                  color: AppColors.primaryBlue,
                ),
                const SizedBox(width: AppSpacing.md),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: Text(
                              'AI Scam Checker',
                              style: Theme.of(context).textTheme.titleMedium,
                            ),
                          ),
                          StatusBadge(
                            label: l10n.placeholderBadge,
                            tone: StatusTone.info,
                          ),
                        ],
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'Analyze suspicious SMS, WhatsApp messages, or screenshots (Phase 3).',
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: AppSpacing.md),
          SaathiCard(
            onTap: () => context.push('/suraksha/complaint'),
            child: Row(
              children: [
                const Icon(LucideIcons.fileWarning, color: AppColors.warning),
                const SizedBox(width: AppSpacing.md),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: Text(
                              'Fraud Complaint & Reconstruction',
                              style: Theme.of(context).textTheme.titleMedium,
                            ),
                          ),
                          StatusBadge(
                            label: l10n.placeholderBadge,
                            tone: StatusTone.info,
                          ),
                        ],
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'Reconstruct incident details and track simulated escalation (Phase 3).',
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
