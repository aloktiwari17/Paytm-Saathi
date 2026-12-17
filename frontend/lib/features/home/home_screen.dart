import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';
import 'package:saathi/core/storage/local_prefs.dart';
import 'package:saathi/core/theme/app_colors.dart';
import 'package:saathi/core/theme/app_spacing.dart';
import 'package:saathi/features/home/home_provider.dart';
import 'package:saathi/features/home/widgets/financial_overview_card.dart';
import 'package:saathi/features/home/widgets/saathi_brand_mark.dart';
import 'package:saathi/features/home/widgets/service_tiles_row.dart';
import 'package:saathi/features/home/widgets/voice_hero_section.dart';
import 'package:saathi/l10n/app_localizations.dart';
import 'package:saathi/shared/widgets/state_views.dart';
import 'package:saathi/shared/widgets/voice_sheet.dart';

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final dashboardAsync = ref.watch(homeDashboardProvider);
    final currentLang = ref.watch(languageProvider);

    return Scaffold(
      backgroundColor: AppColors.background,
      body: SafeArea(
        bottom: false,
        child: dashboardAsync.when(
          loading: () => const LoadingStateView(),
          error: (err, _) => ErrorStateView(
            message: err.toString(),
            onRetry: () => ref.read(homeDashboardProvider.notifier).refresh(),
          ),
          data: (data) {
            final firstName = data.personaName.trim().split(' ').first;
            final initials = data.personaName
                .trim()
                .split(' ')
                .where((p) => p.isNotEmpty)
                .take(2)
                .map((p) => p[0].toUpperCase())
                .join();

            return RefreshIndicator(
              onRefresh: () =>
                  ref.read(homeDashboardProvider.notifier).refresh(),
              child: ListView(
                padding: const EdgeInsets.fromLTRB(
                  AppSpacing.lg,
                  AppSpacing.sm,
                  AppSpacing.lg,
                  AppSpacing.xl,
                ),
                children: [
                  // 1. Compact Premium Header
                  Row(
                    children: [
                      const Flexible(child: SaathiBrandMark()),
                      const SizedBox(width: 6),
                      Flexible(
                        child: FittedBox(
                          fit: BoxFit.scaleDown,
                          alignment: Alignment.centerRight,
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              // Compact Simulation indicator
                              Container(
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 9,
                                  vertical: 5,
                                ),
                                decoration: BoxDecoration(
                                  color: const Color(0xFFE0F5F4),
                                  borderRadius: BorderRadius.circular(
                                    AppSpacing.radiusXl,
                                  ),
                                ),
                                child: Text(
                                  l10n.simulationLabel,
                                  style: Theme.of(context).textTheme.labelSmall
                                      ?.copyWith(
                                        color: const Color(0xFF0F766E),
                                        fontWeight: FontWeight.w600,
                                        fontSize: 11,
                                      ),
                                ),
                              ),
                              const SizedBox(width: 6),
                              // Compact Language selector
                              PopupMenuButton<SaathiLanguage>(
                                tooltip: l10n.languageSetting,
                                initialValue: currentLang,
                                onSelected: (lang) => ref
                                    .read(languageProvider.notifier)
                                    .setLanguage(lang),
                                itemBuilder: (context) => SaathiLanguage.values
                                    .map(
                                      (lang) => PopupMenuItem<SaathiLanguage>(
                                        value: lang,
                                        child: Text(lang.nativeLabel),
                                      ),
                                    )
                                    .toList(),
                                child: Container(
                                  padding: const EdgeInsets.symmetric(
                                    horizontal: 8,
                                    vertical: 5,
                                  ),
                                  decoration: BoxDecoration(
                                    color: AppColors.surface,
                                    borderRadius: BorderRadius.circular(
                                      AppSpacing.radiusXl,
                                    ),
                                    border: Border.all(color: AppColors.border),
                                  ),
                                  child: Row(
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                      Text(
                                        currentLang.shortCode,
                                        style: Theme.of(context)
                                            .textTheme
                                            .labelSmall
                                            ?.copyWith(
                                              color: AppColors.primaryNavy,
                                              fontWeight: FontWeight.w700,
                                              fontSize: 11,
                                            ),
                                      ),
                                      const SizedBox(width: 2),
                                      const Icon(
                                        LucideIcons.chevronDown,
                                        size: 12,
                                        color: AppColors.textSecondary,
                                      ),
                                    ],
                                  ),
                                ),
                              ),
                              const SizedBox(width: 6),
                              // Circular Profile Avatar
                              InkWell(
                                onTap: () => context.go('/profile'),
                                customBorder: const CircleBorder(),
                                child: CircleAvatar(
                                  radius: 16,
                                  backgroundColor: AppColors.primaryNavy,
                                  child: Text(
                                    initials.isEmpty ? 'S' : initials,
                                    style: const TextStyle(
                                      color: Colors.white,
                                      fontSize: 11,
                                      fontWeight: FontWeight.w700,
                                    ),
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: AppSpacing.lg),

                  // 2. Personalized Greeting + 1-Tap Emergency Fraud Help
                  Row(
                    crossAxisAlignment: CrossAxisAlignment.center,
                    children: [
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              '${l10n.greetingPrefix} $firstName!',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: Theme.of(context).textTheme.headlineSmall
                                  ?.copyWith(
                                    fontSize: 21,
                                    fontWeight: FontWeight.w700,
                                    color: AppColors.primaryNavy,
                                  ),
                            ),
                            const SizedBox(height: 2),
                            Text(
                              l10n.supportingGreeting,
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                              style: Theme.of(context).textTheme.bodyMedium
                                  ?.copyWith(fontSize: 13),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(width: AppSpacing.sm),
                      Material(
                        color: AppColors.emergency,
                        borderRadius: BorderRadius.circular(
                          AppSpacing.radiusXl,
                        ),
                        child: InkWell(
                          onTap: () => context.push('/emergency'),
                          borderRadius: BorderRadius.circular(
                            AppSpacing.radiusXl,
                          ),
                          child: Padding(
                            padding: const EdgeInsets.symmetric(
                              horizontal: 12,
                              vertical: 9,
                            ),
                            child: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                const Icon(
                                  LucideIcons.phoneCall,
                                  color: Colors.white,
                                  size: 14,
                                ),
                                const SizedBox(width: 6),
                                Text(
                                  l10n.fraudHelpLabel,
                                  style: const TextStyle(
                                    color: Colors.white,
                                    fontSize: 12,
                                    fontWeight: FontWeight.w700,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: AppSpacing.md),

                  // 3. AI Voice Assistant Hero (Design B centerpiece)
                  VoiceHeroSection(
                    onTapMic: () => showSaathiVoiceSheet(context),
                  ),
                  const SizedBox(height: AppSpacing.md),

                  // 4. Three Primary Pastel Service Tiles (Designs B + C)
                  const ServiceTilesRow(),
                  const SizedBox(height: AppSpacing.md),

                  // 5. Compact Financial Overview Card (Design A)
                  FinancialOverviewCard(
                    weeklyEarningsPaise: data.weeklyEarningsPaise,
                    upcomingEmiPaise: data.upcomingEmiPaise,
                    cashBeforeEmiPaise: data.cashBeforeEmiPaise,
                  ),
                ],
              ),
            );
          },
        ),
      ),
    );
  }
}
