import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';
import 'package:saathi/core/theme/app_colors.dart';
import 'package:saathi/core/theme/app_spacing.dart';
import 'package:saathi/features/home/home_provider.dart';
import 'package:saathi/l10n/app_localizations.dart';
import 'package:saathi/shared/widgets/saathi_card.dart';
import 'package:saathi/shared/widgets/state_views.dart';
import 'package:saathi/shared/widgets/status_badge.dart';

class CasesShellScreen extends ConsumerWidget {
  const CasesShellScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final dashboardAsync = ref.watch(homeDashboardProvider);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.navCases)),
      body: dashboardAsync.when(
        loading: () => const LoadingStateView(),
        error: (err, _) => ErrorStateView(
          message: err.toString(),
          onRetry: () => ref.read(homeDashboardProvider.notifier).refresh(),
        ),
        data: (data) {
          if (data.sampleCases.isEmpty) {
            return const EmptyStateView(
              title: 'No cases yet',
              subtitle: 'Your simulated loan, insurance, and fraud records will appear here.',
            );
          }
          return ListView.separated(
            padding: AppSpacing.screenPadding,
            itemCount: data.sampleCases.length,
            separatorBuilder: (_, _) => const SizedBox(height: AppSpacing.md),
            itemBuilder: (context, index) {
              final item = data.sampleCases[index];
              return SaathiCard(
                onTap: () => context.push('/cases/${item.id}'),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        StatusBadge(
                          label: item.moduleType.toUpperCase(),
                          tone: StatusTone.info,
                        ),
                        const SizedBox(width: AppSpacing.sm),
                        StatusBadge(
                          label: item.status,
                          tone: StatusTone.warning,
                        ),
                        const Spacer(),
                        Text(
                          item.ticketRef,
                          style: Theme.of(context).textTheme.labelSmall,
                        ),
                      ],
                    ),
                    const SizedBox(height: AppSpacing.md),
                    Text(
                      item.title,
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    const SizedBox(height: AppSpacing.xs),
                    Text(
                      item.summary,
                      style: Theme.of(context).textTheme.bodyMedium,
                    ),
                    const SizedBox(height: AppSpacing.sm),
                    const Row(
                      children: [
                        Icon(
                          LucideIcons.info,
                          size: 14,
                          color: AppColors.textSecondary,
                        ),
                        SizedBox(width: 4),
                        Text(
                          'Simulated record • Tap for Case Details placeholder',
                          style: TextStyle(
                            fontSize: 12,
                            color: AppColors.textSecondary,
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              );
            },
          );
        },
      ),
    );
  }
}
