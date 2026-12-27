import 'package:flutter/material.dart';
import 'package:saathi/core/theme/app_colors.dart';

/// One family per screen. Noto remains available for missing Devanagari glyphs.
extension SaathiScript on Locale {
  bool get usesYatra => languageCode == 'hi' || languageCode == 'mr';

  String get uiFont =>
      usesYatra ? AppTypography.yatra : AppTypography.primaryFont;

  List<String> get uiFallbacks => usesYatra
      ? const ['Noto Devanagari', AppTypography.primaryFont]
      : AppTypography.fontFallbacks;

  // Yatra One ships as a single regular face. Avoid synthetic bold and
  // negative Latin tracking on joined Devanagari text.
  FontWeight weight(FontWeight latin) => usesYatra ? FontWeight.w400 : latin;
  double tracking(double latin) => usesYatra ? 0 : latin;

  String displayDigits(String value) => usesYatra
      ? value.replaceAllMapped(
          RegExp('[0-9]'),
          (m) => String.fromCharCode(0x0966 + m[0]!.codeUnitAt(0) - 0x30),
        )
      : value;
}

class AppTypography {
  AppTypography._();

  static const String primaryFont = 'DM Sans';
  static const String yatra = 'Yatra One';
  static const List<String> fontFallbacks = ['Noto Devanagari'];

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
