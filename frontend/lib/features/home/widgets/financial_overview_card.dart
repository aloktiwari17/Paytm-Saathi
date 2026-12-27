import 'package:flutter/material.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';
import 'package:saathi/core/theme/app_colors.dart';
import 'package:saathi/core/theme/app_spacing.dart';
import 'package:saathi/core/utils/currency_formatter.dart';
import 'package:saathi/l10n/app_localizations.dart';

/// Compact overview using the Saathi ink and teal palette.
class FinancialOverviewCard extends StatelessWidget {
  const FinancialOverviewCard({
    super.key,
    required this.weeklyEarningsPaise,
    required this.upcomingEmiPaise,
    required this.sampleDailyEarningsPaise,
  });

  final int? weeklyEarningsPaise;
  final int? upcomingEmiPaise;
  final int? sampleDailyEarningsPaise;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(AppSpacing.lg),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [AppColors.primaryNavy, Color(0xFF064B45)],
        ),
        borderRadius: BorderRadius.circular(AppSpacing.radiusLg),
        boxShadow: [
          BoxShadow(
            color: AppColors.primaryNavy.withValues(alpha: 0.16),
            blurRadius: 14,
            offset: const Offset(0, 6),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Top highlight row: Weekly Earnings + Simulated tag
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      l10n.weeklyEarningsShort,
                      style: Theme.of(context).textTheme.labelSmall
                          ?.copyWith(color: Colors.white70),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      weeklyEarningsPaise == null
                          ? '—'
                          : formatIndianRupees(weeklyEarningsPaise!),
                      style: Theme.of(context).textTheme.headlineMedium
                          ?.copyWith(
                            color: Colors.white,
                            fontWeight: FontWeight.w700,
                            fontSize: 26,
                          ),
                    ),
                  ],
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 10,
                  vertical: 4,
                ),
                decoration: BoxDecoration(
                  color: AppColors.primaryBlue.withValues(alpha: 0.35),
                  borderRadius: BorderRadius.circular(AppSpacing.radiusXl),
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(
                      LucideIcons.wallet,
                      size: 12,
                      color: Color(0xFFFFB328),
                    ),
                    const SizedBox(width: 5),
                    Text(
                      l10n.simulatedDataTag,
                      style: Theme.of(context).textTheme.labelSmall?.copyWith(
                        color: const Color(0xFFF2EBD6),
                        fontSize: 11,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: AppSpacing.md),
          // Grouped values for Demo EMI and historical daily earnings
          Container(
            padding: const EdgeInsets.symmetric(
              horizontal: AppSpacing.md,
              vertical: AppSpacing.sm + 2,
            ),
            decoration: BoxDecoration(
              color: AppColors.primaryBlue.withValues(alpha: 0.28),
              borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
            ),
            child: Row(
              children: [
                Expanded(
                  child: _SubMetric(
                    label: l10n.nextEmiShort,
                    value: upcomingEmiPaise == null
                        ? '—'
                        : formatIndianRupees(upcomingEmiPaise!),
                    valueColor: Colors.white,
                  ),
                ),
                Container(
                  width: 1,
                  height: 28,
                  color: Colors.white.withValues(alpha: 0.18),
                ),
                const SizedBox(width: AppSpacing.md),
                Expanded(
                  child: _SubMetric(
                    label: l10n.sampleDailyEarningsLabel,
                    value: sampleDailyEarningsPaise == null
                        ? '—'
                        : formatIndianRupees(sampleDailyEarningsPaise!),
                    valueColor: const Color(0xFF5EEAD4),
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

class _SubMetric extends StatelessWidget {
  const _SubMetric({
    required this.label,
    required this.value,
    required this.valueColor,
  });

  final String label;
  final String value;
  final Color valueColor;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: Theme.of(context).textTheme.labelSmall
              ?.copyWith(color: Colors.white70, fontSize: 11.5),
        ),
        const SizedBox(height: 2),
        Text(
          value,
          style: Theme.of(context).textTheme.titleMedium
              ?.copyWith(color: valueColor, fontWeight: FontWeight.w700),
        ),
      ],
    );
  }
}
