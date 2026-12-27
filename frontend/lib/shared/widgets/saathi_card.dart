import 'package:flutter/material.dart';
import 'package:saathi/core/theme/app_colors.dart';
import 'package:saathi/core/theme/app_spacing.dart';

/// Paper surface with semantic selection and optional tap handler.
class SaathiCard extends StatelessWidget {
  const SaathiCard({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(AppSpacing.lg),
    this.backgroundColor = AppColors.surface,
    this.borderColor = AppColors.border,
    this.onTap,
  });

  final Widget child;
  final EdgeInsetsGeometry padding;
  final Color backgroundColor;
  final Color borderColor;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final content = Padding(padding: padding, child: child);
    return Material(
      color: backgroundColor == AppColors.surface
          ? Theme.of(context).colorScheme.surfaceContainer
          : backgroundColor == AppColors.warningBg
          ? Theme.of(context).colorScheme.surfaceContainerHigh
          : Theme.of(context).brightness == Brightness.dark
          ? Theme.of(context).colorScheme.primary.withValues(alpha: .15)
          : backgroundColor,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(AppSpacing.radiusLg),
      ),
      clipBehavior: Clip.antiAlias,
      child: onTap != null ? InkWell(onTap: onTap, child: content) : content,
    );
  }
}
