import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';
import 'package:saathi/core/storage/local_prefs.dart';
import 'package:saathi/core/theme/app_colors.dart';
import 'package:saathi/core/theme/app_spacing.dart';
import 'package:saathi/l10n/app_localizations.dart';
import 'package:saathi/shared/widgets/saathi_button.dart';
import 'package:saathi/shared/widgets/saathi_card.dart';

class OnboardingScreen extends ConsumerWidget {
  const OnboardingScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final selectedLang = ref.watch(languageProvider);

    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: AppSpacing.screenPadding,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const SizedBox(height: AppSpacing.md),
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: AppColors.primaryNavy,
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: const Icon(
                      LucideIcons.shieldCheck,
                      color: Colors.white,
                      size: 24,
                    ),
                  ),
                  const SizedBox(width: AppSpacing.md),
                  Expanded(
                    child: Text(
                      l10n.onboardingWelcome,
                      style: Theme.of(context).textTheme.headlineMedium,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: AppSpacing.md),
              Text(
                l10n.onboardingSubtitle,
                style: Theme.of(context).textTheme.bodyLarge,
              ),
              const SizedBox(height: AppSpacing.xl),
              Text(
                l10n.selectLanguageTitle,
                style: Theme.of(context).textTheme.titleMedium,
              ),
              const SizedBox(height: AppSpacing.md),
              ...SaathiLanguage.values.map((lang) {
                final isSelected = lang == selectedLang;
                return Padding(
                  padding: const EdgeInsets.only(bottom: AppSpacing.sm),
                  child: SaathiCard(
                    borderColor: isSelected
                        ? AppColors.primaryBlue
                        : AppColors.border,
                    backgroundColor: isSelected
                        ? const Color(0xFFEFF6FF)
                        : AppColors.surface,
                    onTap: () =>
                        ref.read(languageProvider.notifier).setLanguage(lang),
                    child: Row(
                      children: [
                        Icon(
                          isSelected
                              ? LucideIcons.circleCheck
                              : LucideIcons.circle,
                          color: isSelected
                              ? AppColors.primaryBlue
                              : AppColors.textSecondary,
                          size: 20,
                        ),
                        const SizedBox(width: AppSpacing.md),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                lang.nativeLabel,
                                style: Theme.of(context).textTheme.titleMedium,
                              ),
                              Text(
                                lang.label,
                                style: Theme.of(context).textTheme.labelSmall,
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                );
              }),
              const SizedBox(height: AppSpacing.lg),
              SaathiCard(
                backgroundColor: AppColors.warningBg,
                borderColor: AppColors.warning.withValues(alpha: 0.35),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Icon(
                      LucideIcons.info,
                      color: AppColors.warning,
                      size: 20,
                    ),
                    const SizedBox(width: AppSpacing.md),
                    Expanded(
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
                  ],
                ),
              ),
              const SizedBox(height: AppSpacing.xl),
              SaathiButton(
                label: l10n.getStarted,
                icon: LucideIcons.arrowRight,
                onPressed: () async {
                  await ref
                      .read(localPrefsProvider)
                      .setOnboardingCompleted(true);
                  if (context.mounted) {
                    context.go('/home');
                  }
                },
              ),
            ],
          ),
        ),
      ),
    );
  }
}
