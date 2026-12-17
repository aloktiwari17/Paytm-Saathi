import 'package:flutter/material.dart';
import 'package:saathi/core/theme/app_colors.dart';

/// Typography tokens pairing Plus Jakarta Sans with Noto Sans Devanagari.
class AppTypography {
  AppTypography._();

  static const String primaryFont = 'Plus Jakarta Sans';
  static const List<String> fontFallbacks = [
    'Noto Sans Devanagari',
    'sans-serif',
  ];

  static TextTheme get textTheme => const TextTheme(
    headlineMedium: TextStyle(
      fontFamily: primaryFont,
      fontFamilyFallback: fontFallbacks,
      fontSize: 24,
      fontWeight: FontWeight.w700,
      height: 1.28,
      color: AppColors.textPrimary,
    ),
    headlineSmall: TextStyle(
      fontFamily: primaryFont,
      fontFamilyFallback: fontFallbacks,
      fontSize: 20,
      fontWeight: FontWeight.w600,
      height: 1.32,
      color: AppColors.textPrimary,
    ),
    titleMedium: TextStyle(
      fontFamily: primaryFont,
      fontFamilyFallback: fontFallbacks,
      fontSize: 16,
      fontWeight: FontWeight.w600,
      height: 1.38,
      color: AppColors.textPrimary,
    ),
    bodyLarge: TextStyle(
      fontFamily: primaryFont,
      fontFamilyFallback: fontFallbacks,
      fontSize: 15,
      fontWeight: FontWeight.w400,
      height: 1.48,
      color: AppColors.textPrimary,
    ),
    bodyMedium: TextStyle(
      fontFamily: primaryFont,
      fontFamilyFallback: fontFallbacks,
      fontSize: 14,
      fontWeight: FontWeight.w400,
      height: 1.45,
      color: AppColors.textSecondary,
    ),
    labelLarge: TextStyle(
      fontFamily: primaryFont,
      fontFamilyFallback: fontFallbacks,
      fontSize: 15,
      fontWeight: FontWeight.w600,
      height: 1.2,
    ),
    labelSmall: TextStyle(
      fontFamily: primaryFont,
      fontFamilyFallback: fontFallbacks,
      fontSize: 12,
      fontWeight: FontWeight.w500,
      height: 1.3,
      color: AppColors.textSecondary,
    ),
  );
}
