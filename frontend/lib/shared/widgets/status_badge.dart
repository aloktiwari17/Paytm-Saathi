import 'package:flutter/material.dart';
import 'package:saathi/core/theme/app_colors.dart';
import 'package:saathi/core/theme/app_spacing.dart';

enum StatusTone { info, success, warning, emergency, neutral }

/// Semantic status pill for case states, simulation badges, and Phase 1 tags.
class StatusBadge extends StatelessWidget {
  const StatusBadge({
    super.key,
    required this.label,
    this.tone = StatusTone.neutral,
    this.icon,
  });

  final String label;
  final StatusTone tone;
  final IconData? icon;

  @override
  Widget build(BuildContext context) {
    final (bg, fg) = switch (tone) {
      StatusTone.success => (AppColors.successBg, AppColors.success),
      StatusTone.warning => (AppColors.warningBg, AppColors.warning),
      StatusTone.emergency => (AppColors.emergencyBg, AppColors.emergency),
      StatusTone.info => (const Color(0xFFEFF6FF), AppColors.primaryBlue),
      StatusTone.neutral => (AppColors.surfaceWarm, AppColors.textSecondary),
    };

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(AppSpacing.radiusXl),
        border: Border.all(color: fg.withValues(alpha: 0.25)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (icon != null) ...[
            Icon(icon, size: 13, color: fg),
            const SizedBox(width: 4),
          ],
          Text(
            label,
            style: Theme.of(context).textTheme.labelSmall
                ?.copyWith(color: fg, fontWeight: FontWeight.w600),
          ),
        ],
      ),
    );
  }
}
