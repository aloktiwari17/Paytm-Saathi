import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:saathi/features/ai_services/models/ai_models.dart';

/// 100% offline emergency trigger detector and static localized guidance loader.
///
/// Never calls any LLM, network endpoint, or backend service. Loads the shared
/// rule and guidance JSON files from `assets/data/`.
class OfflineEmergencyService {
  static const String triggersAssetPath = 'assets/data/emergency_triggers.json';
  static const String guidanceAssetPath = 'assets/data/emergency_guidance.json';

  final AssetBundle _bundle;
  Map<String, dynamic>? _triggersCache;
  Map<String, dynamic>? _guidanceCache;

  OfflineEmergencyService({AssetBundle? bundle}) : _bundle = bundle ?? rootBundle;

  /// Pure synchronous evaluation when JSON payloads are already loaded (also used in tests).
  OfflineEmergencyResult evaluateFromMaps({
    required String text,
    required Map<String, dynamic> triggersJson,
    required Map<String, dynamic> guidanceJson,
    String language = 'hinglish',
  }) {
    final normalized = text.trim();
    final safeExclusions = (triggersJson['safe_exclusions'] as List? ?? const [])
        .map((p) => RegExp(p.toString(), caseSensitive: false))
        .toList();

    final isExcluded = safeExclusions.any((rx) => rx.hasMatch(normalized));
    final matchedCodes = <String>[];
    final matchedReasons = <String>[];

    if (!isExcluded && normalized.isNotEmpty) {
      final rules = triggersJson['rules'] as List? ?? const [];
      for (final rawRule in rules) {
        if (rawRule is! Map) continue;
        final code = rawRule['code']?.toString() ?? '';
        final reason = rawRule['reason']?.toString() ?? '';
        final patterns = rawRule['patterns'] as List? ?? const [];
        for (final pat in patterns) {
          final rx = RegExp(pat.toString(), caseSensitive: false);
          if (rx.hasMatch(normalized)) {
            matchedCodes.add(code);
            matchedReasons.add(reason);
            break;
          }
        }
      }
    }

    final langKey = _normalizeLang(language);
    final locales = guidanceJson['locales'] as Map? ?? const {};
    final locale = (locales[langKey] ?? locales['hinglish'] ?? locales['en'] ?? const {}) as Map;

    return OfflineEmergencyResult(
      emergency: matchedCodes.isNotEmpty,
      matchedCodes: matchedCodes,
      matchedReasons: matchedReasons,
      title: locale['title']?.toString() ?? 'Immediate Fraud Emergency Steps',
      helplineNumber: guidanceJson['helpline_number']?.toString() ?? '1930',
      cybercrimePortal: guidanceJson['cybercrime_portal']?.toString() ?? 'https://cybercrime.gov.in',
      steps: (locale['steps'] as List? ?? const []).map((e) => e.toString()).toList(),
    );
  }

  Future<OfflineEmergencyResult> evaluate(
    String text, {
    String language = 'hinglish',
  }) async {
    _triggersCache ??= jsonDecode(await _bundle.loadString(triggersAssetPath)) as Map<String, dynamic>;
    _guidanceCache ??= jsonDecode(await _bundle.loadString(guidanceAssetPath)) as Map<String, dynamic>;
    return evaluateFromMaps(
      text: text,
      triggersJson: _triggersCache!,
      guidanceJson: _guidanceCache!,
      language: language,
    );
  }

  String _normalizeLang(String lang) {
    final l = lang.toLowerCase().trim();
    if (l == 'en' || l == 'hi' || l == 'mr' || l == 'hinglish') return l;
    if (l.startsWith('hi')) return 'hi';
    if (l.startsWith('mr')) return 'mr';
    if (l.startsWith('en')) return 'en';
    return 'hinglish';
  }
}
