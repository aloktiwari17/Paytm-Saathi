import 'package:flutter/material.dart';
import 'package:saathi/core/theme/app_colors.dart';
import 'package:saathi/core/theme/app_spacing.dart';

enum SaathiButtonVariant { primary, secondary, emergency }

/// Accessible button with minimum 52dp height and built-in loading state.
class SaathiButton extends StatelessWidget {
  const SaathiButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.icon,
    this.variant = SaathiButtonVariant.primary,
    this.isLoading = false,
  });

  final String label;
  final VoidCallback? onPressed;
  final IconData? icon;
  final SaathiButtonVariant variant;
  final bool isLoading;

  @override
  Widget build(BuildContext context) {
    final effectiveOnPressed = isLoading ? null : onPressed;
    final child = isLoading
        ? const SizedBox(
            width: 20,
            height: 20,
            child: CircularProgressIndicator(strokeWidth: 2),
          )
        : Row(
            mainAxisAlignment: MainAxisAlignment.center,
            mainAxisSize: MainAxisSize.min,
            children: [
              if (icon != null) ...[
                Icon(icon, size: 18),
                const SizedBox(width: AppSpacing.sm),
              ],
              Flexible(child: Text(label, overflow: TextOverflow.ellipsis)),
            ],
          );

    if (variant == SaathiButtonVariant.secondary) {
      return OutlinedButton(onPressed: effectiveOnPressed, child: child);
    }

    final bgColor = variant == SaathiButtonVariant.emergency
        ? AppColors.emergency
        : AppColors.primaryBlue;

    return FilledButton(
      onPressed: effectiveOnPressed,
      style: FilledButton.styleFrom(
        backgroundColor: bgColor,
        foregroundColor: Colors.white,
        minimumSize: const Size(48, 52),
      ),
      child: child,
    );
  }
}
