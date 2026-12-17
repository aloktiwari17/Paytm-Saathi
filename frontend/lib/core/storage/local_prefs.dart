import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Supported user-facing languages including Hinglish as a distinct selection.
enum SaathiLanguage {
  hinglish(
    code: 'hinglish',
    label: 'Hinglish',
    nativeLabel: 'Hinglish (Hindi + English)',
    locale: Locale('en'),
  ),
  hindi(
    code: 'hi',
    label: 'Hindi',
    nativeLabel: 'हिन्दी',
    locale: Locale('hi'),
  ),
  marathi(
    code: 'mr',
    label: 'Marathi',
    nativeLabel: 'मराठी',
    locale: Locale('mr'),
  ),
  english(
    code: 'en',
    label: 'English',
    nativeLabel: 'English',
    locale: Locale('en'),
  );

  const SaathiLanguage({
    required this.code,
    required this.label,
    required this.nativeLabel,
    required this.locale,
  });

  final String code;
  final String label;
  final String nativeLabel;
  final Locale locale;

  String get shortCode => switch (this) {
    SaathiLanguage.hinglish => 'HG',
    SaathiLanguage.hindi => 'HI',
    SaathiLanguage.marathi => 'MR',
    SaathiLanguage.english => 'EN',
  };

  static SaathiLanguage fromCode(String? code) {
    return SaathiLanguage.values.firstWhere(
      (lang) => lang.code == code,
      orElse: () => SaathiLanguage.hinglish,
    );
  }
}

final sharedPreferencesProvider = Provider<SharedPreferences>((ref) {
  throw UnimplementedError(
    'sharedPreferencesProvider must be overridden in main.dart',
  );
});

final localPrefsProvider = Provider<LocalPreferences>((ref) {
  return LocalPreferences(ref.watch(sharedPreferencesProvider));
});

/// Wrapper around SharedPreferences for non-sensitive application settings.
class LocalPreferences {
  LocalPreferences(this._prefs);

  final SharedPreferences _prefs;

  static const _keyLanguage = 'saathi_language';
  static const _keyOnboardingDone = 'saathi_onboarding_done';
  static const _keyThemeMode = 'saathi_theme_mode';

  SaathiLanguage getLanguage() =>
      SaathiLanguage.fromCode(_prefs.getString(_keyLanguage));

  Future<void> setLanguage(SaathiLanguage lang) =>
      _prefs.setString(_keyLanguage, lang.code);

  bool isOnboardingCompleted() => _prefs.getBool(_keyOnboardingDone) ?? false;

  Future<void> setOnboardingCompleted(bool completed) =>
      _prefs.setBool(_keyOnboardingDone, completed);

  String getThemeMode() => _prefs.getString(_keyThemeMode) ?? 'light';

  Future<void> setThemeMode(String mode) =>
      _prefs.setString(_keyThemeMode, mode);
}

final languageProvider = NotifierProvider<LanguageNotifier, SaathiLanguage>(
  LanguageNotifier.new,
);

class LanguageNotifier extends Notifier<SaathiLanguage> {
  @override
  SaathiLanguage build() {
    return ref.watch(localPrefsProvider).getLanguage();
  }

  Future<void> setLanguage(SaathiLanguage lang) async {
    state = lang;
    await ref.read(localPrefsProvider).setLanguage(lang);
  }
}
