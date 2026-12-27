import 'package:saathi/core/theme/safar_art.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:saathi/shared/journey.dart';
import 'package:go_router/go_router.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';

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
      appBar: AppBar(
        title: SafarTitle(7, l10n.navCases),
        actions: [
          TextButton.icon(
            onPressed: () => context.push('/history'),
            icon: const Icon(Icons.history),
            label: Text(
              tr(context, 'Saved cases', 'सहेजे गए केस', 'जतन केलेली प्रकरणे'),
            ),
          ),
        ],
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(52),
          child: FilledButton.icon(
            icon: const Icon(Icons.receipt_long),
            onPressed: () => context.push('/tickets'),
            label: Text(
              tr(
                context,
                'My support tickets',
                'मेरी शिकायतें',
                'माझ्या तक्रारी',
              ),
            ),
          ),
        ),
      ),
      body: dashboardAsync.when(
        loading: () => const LoadingStateView(),
        error: (err, _) => ErrorStateView(
          message: err.toString(),
          onRetry: () => ref.read(homeDashboardProvider.notifier).refresh(),
        ),
        data: (data) {
          if (data.sampleCases.isEmpty) {
            return EmptyStateView(
              title: tr(
                context,
                'No cases yet',
                'कोई केस नहीं',
                'अजून प्रकरणे नाहीत',
              ),
              subtitle: l10n.simulationLabel,
            );
          }
          return ListView.separated(
            padding: AppSpacing.screenPadding,
            itemCount: data.sampleCases.length,
            separatorBuilder: (_, _) => const SizedBox(height: AppSpacing.md),
            itemBuilder: (context, index) {
              final item = data.sampleCases[index];
              return SaathiCard(
                onTap: () => context.push(
                  item.moduleType == 'fraud'
                      ? '/tickets'
                      : '/${item.moduleType}',
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Wrap(
                      spacing: AppSpacing.sm,
                      runSpacing: AppSpacing.xs,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      children: [
                        StatusBadge(
                          label: l10n.simulationLabel,
                          tone: StatusTone.info,
                        ),
                        StatusBadge(
                          label: switch (item.status) {
                            'DRAFT' => tr(context, 'Draft', 'मसौदा', 'मसुदा'),
                            'REVIEW_PENDING' => tr(
                              context,
                              'Awaiting review',
                              'समीक्षा बाकी',
                              'तपासणी बाकी',
                            ),
                            _ => tr(context, 'Submitted', 'दर्ज', 'दाखल'),
                          },
                          tone: StatusTone.warning,
                        ),
                        Text(
                          item.ticketRef,
                          style: Theme.of(context).textTheme.labelSmall,
                        ),
                      ],
                    ),
                    const SizedBox(height: AppSpacing.md),
                    Text(switch (item.moduleType) {
                      'loan' => l10n.loanModuleTitle,
                      'insurance' => l10n.insuranceModuleTitle,
                      _ => l10n.surakshaModuleTitle,
                    }, style: Theme.of(context).textTheme.titleMedium),
                    const SizedBox(height: AppSpacing.xs),
                    Text(switch (item.moduleType) {
                      'loan' => tr(
                        context,
                        item.summary,
                        'ऋण ₹25,000 • मासिक EMI ₹2,700',
                        'कर्ज ₹25,000 • मासिक हप्ता ₹2,700',
                      ),
                      'insurance' => tr(
                        context,
                        item.summary,
                        'दुर्घटना दावे के दस्तावेज़ बाकी',
                        'अपघात दाव्याची कागदपत्रे बाकी',
                      ),
                      _ => tr(
                        context,
                        item.summary,
                        'फ़र्ज़ी बोनस का UPI अनुरोध',
                        'बनावट बोनसची UPI विनंती',
                      ),
                    }, style: Theme.of(context).textTheme.bodyMedium),
                    const SizedBox(height: AppSpacing.sm),
                    Row(
                      children: [
                        Icon(LucideIcons.info, size: 14),
                        SizedBox(width: 4),
                        Expanded(
                          child: Text(
                            tr(
                              context,
                              'Open service',
                              'सेवा खोलें',
                              'सेवा उघडा',
                            ),
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(fontSize: 12),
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
