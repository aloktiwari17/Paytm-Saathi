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

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  String _formatInr(int paise) {
    final rupees = (paise / 100).round();
    return '₹$rupees';
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final dashboardAsync = ref.watch(homeDashboardProvider);

    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.appTitle),
        actions: [
          IconButton(
            tooltip: 'Refresh',
            onPressed: () => ref.read(homeDashboardProvider.notifier).refresh(),
            icon: const Icon(LucideIcons.refreshCw, size: 20),
          ),
        ],
      ),
      body: dashboardAsync.when(
        loading: () => const LoadingStateView(),
        error: (err, _) => ErrorStateView(
          message: err.toString(),
          onRetry: () => ref.read(homeDashboardProvider.notifier).refresh(),
        ),
        data: (data) => RefreshIndicator(
          onRefresh: () => ref.read(homeDashboardProvider.notifier).refresh(),
          child: ListView(
            padding: AppSpacing.screenPadding,
            children: [
              // Personalized greeting & live/offline indicator
              Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          '${l10n.greetingPrefix} ${data.personaName}',
                          style: Theme.of(context).textTheme.headlineSmall,
                        ),
                        const SizedBox(height: 2),
                        Text(
                          '${data.occupation} • ${data.location}',
                          style: Theme.of(context).textTheme.bodyMedium,
                        ),
                      ],
                    ),
                  ),
                  StatusBadge(
                    label: data.backendConnected
                        ? l10n.backendOnline
                        : l10n.backendOffline,
                    tone: data.backendConnected
                        ? StatusTone.success
                        : StatusTone.warning,
                    icon: data.backendConnected
                        ? LucideIcons.check
                        : LucideIcons.wifiOff,
                  ),
                ],
              ),
              const SizedBox(height: AppSpacing.lg),

              // 1-tap Emergency Fraud Help strip
              SaathiCard(
                backgroundColor: AppColors.emergencyBg,
                borderColor: AppColors.emergency.withValues(alpha: 0.35),
                onTap: () => context.push('/emergency'),
                child: Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: AppColors.emergency,
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: const Icon(
                        LucideIcons.phoneCall,
                        color: Colors.white,
                        size: 20,
                      ),
                    ),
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
                          const SizedBox(height: 2),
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

              // Warm-wallet style financial snapshot card (25% Direction B touch)
              Container(
                padding: const EdgeInsets.all(AppSpacing.lg),
                decoration: BoxDecoration(
                  color: AppColors.primaryNavy,
                  borderRadius: BorderRadius.circular(AppSpacing.radiusLg),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: Text(
                            l10n.demoSnapshotTitle,
                            style: Theme.of(context).textTheme.labelSmall
                                ?.copyWith(color: Colors.white70),
                          ),
                        ),
                        const Icon(
                          LucideIcons.wallet,
                          color: Colors.white70,
                          size: 18,
                        ),
                      ],
                    ),
                    const SizedBox(height: AppSpacing.md),
                    Row(
                      children: [
                        Expanded(
                          child: _WalletMetric(
                            label: l10n.earningsLabel,
                            value: _formatInr(data.weeklyEarningsPaise),
                          ),
                        ),
                        Expanded(
                          child: _WalletMetric(
                            label: l10n.upcomingEmiLabel,
                            value: _formatInr(data.upcomingEmiPaise),
                          ),
                        ),
                        Expanded(
                          child: _WalletMetric(
                            label: l10n.cashBeforeEmiLabel,
                            value: _formatInr(data.cashBeforeEmiPaise),
                            highlight: true,
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
              const SizedBox(height: AppSpacing.xl),

              Text(
                l10n.modulesHeading,
                style: Theme.of(context).textTheme.titleMedium,
              ),
              const SizedBox(height: AppSpacing.md),

              _ModuleTile(
                icon: LucideIcons.landmark,
                iconBg: const Color(0xFFEFF6FF),
                iconColor: AppColors.primaryBlue,
                title: l10n.loanModuleTitle,
                subtitle: l10n.loanModuleDesc,
                badge: l10n.placeholderBadge,
                onTap: () => context.push('/loan'),
              ),
              const SizedBox(height: AppSpacing.md),
              _ModuleTile(
                icon: LucideIcons.heartPulse,
                iconBg: AppColors.successBg,
                iconColor: AppColors.success,
                title: l10n.insuranceModuleTitle,
                subtitle: l10n.insuranceModuleDesc,
                badge: l10n.placeholderBadge,
                onTap: () => context.push('/insurance'),
              ),
              const SizedBox(height: AppSpacing.md),
              _ModuleTile(
                icon: LucideIcons.shieldAlert,
                iconBg: AppColors.warningBg,
                iconColor: AppColors.warning,
                title: l10n.surakshaModuleTitle,
                subtitle: l10n.surakshaModuleDesc,
                badge: l10n.placeholderBadge,
                onTap: () => context.go('/suraksha'),
              ),
              const SizedBox(height: AppSpacing.xxl),
            ],
          ),
        ),
      ),
    );
  }
}

class _WalletMetric extends StatelessWidget {
  const _WalletMetric({
    required this.label,
    required this.value,
    this.highlight = false,
  });

  final String label;
  final String value;
  final bool highlight;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: Theme.of(context).textTheme.labelSmall
              ?.copyWith(color: Colors.white70),
        ),
        const SizedBox(height: 4),
        Text(
          value,
          style: Theme.of(context).textTheme.titleMedium?.copyWith(
            color: highlight ? const Color(0xFF5EEAD4) : Colors.white,
            fontWeight: FontWeight.w700,
          ),
        ),
      ],
    );
  }
}

class _ModuleTile extends StatelessWidget {
  const _ModuleTile({
    required this.icon,
    required this.iconBg,
    required this.iconColor,
    required this.title,
    required this.subtitle,
    required this.badge,
    required this.onTap,
  });

  final IconData icon;
  final Color iconBg;
  final Color iconColor;
  final String title;
  final String subtitle;
  final String badge;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return SaathiCard(
      onTap: onTap,
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: iconBg,
              borderRadius: BorderRadius.circular(12),
            ),
            child: Icon(icon, color: iconColor, size: 22),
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
                        title,
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                    ),
                    StatusBadge(label: badge, tone: StatusTone.neutral),
                  ],
                ),
                const SizedBox(height: 4),
                Text(subtitle, style: Theme.of(context).textTheme.bodyMedium),
              ],
            ),
          ),
          const SizedBox(width: AppSpacing.sm),
          const Icon(LucideIcons.chevronRight, color: AppColors.textSecondary),
        ],
      ),
    );
  }
}
