// Manual JSON data models for all Saathi AI service endpoints (no codegen).

class AiMeta {
  final String provider;
  final String model;
  final String approach;
  final bool degraded;
  final bool isMock;
  final bool isSimulated;
  final double latencyMs;
  final String? configHash;
  final List<String> redactions;

  const AiMeta({
    required this.provider,
    required this.model,
    required this.approach,
    required this.degraded,
    required this.isMock,
    required this.isSimulated,
    required this.latencyMs,
    this.configHash,
    this.redactions = const [],
  });

  factory AiMeta.fromJson(Map<String, dynamic> json) {
    return AiMeta(
      provider: json['provider']?.toString() ?? 'unknown',
      model: json['model']?.toString() ?? 'unknown',
      approach: json['approach']?.toString() ?? 'unknown',
      degraded: json['degraded'] == true,
      isMock: json['is_mock'] == true,
      isSimulated: json['is_simulated'] != false,
      latencyMs: (json['latency_ms'] as num?)?.toDouble() ?? 0.0,
      configHash: json['config_hash']?.toString(),
      redactions: _stringList(json['redactions']),
    );
  }

  Map<String, dynamic> toJson() => {
        'provider': provider,
        'model': model,
        'approach': approach,
        'degraded': degraded,
        'is_mock': isMock,
        'is_simulated': isSimulated,
        'latency_ms': latencyMs,
        if (configHash != null) 'config_hash': configHash,
        'redactions': redactions,
      };
}

class IntentRouteResult {
  final String intent;
  final String pillar;
  final String detectedLanguage;
  final double confidence;
  final bool emergencyTriggered;
  final AiMeta meta;

  const IntentRouteResult({
    required this.intent,
    required this.pillar,
    required this.detectedLanguage,
    required this.confidence,
    required this.emergencyTriggered,
    required this.meta,
  });

  factory IntentRouteResult.fromJson(Map<String, dynamic> json) {
    return IntentRouteResult(
      intent: json['intent']?.toString() ?? 'GENERAL_HELP',
      pillar: json['pillar']?.toString() ?? 'general',
      detectedLanguage: json['detected_language']?.toString() ?? 'hinglish',
      confidence: (json['confidence'] as num?)?.toDouble() ?? 0.0,
      emergencyTriggered: json['emergency_triggered'] == true,
      meta: AiMeta.fromJson(_asMap(json['meta'])),
    );
  }

  Map<String, dynamic> toJson() => {
        'intent': intent,
        'pillar': pillar,
        'detected_language': detectedLanguage,
        'confidence': confidence,
        'emergency_triggered': emergencyTriggered,
        'meta': meta.toJson(),
      };
}

class SpeechTranscriptResult {
  final String text;
  final String normalizedText;
  final String language;
  final double confidence;
  final bool emergencyTriggered;
  final AiMeta meta;

  const SpeechTranscriptResult({
    required this.text,
    required this.normalizedText,
    required this.language,
    required this.confidence,
    required this.emergencyTriggered,
    required this.meta,
  });

  factory SpeechTranscriptResult.fromJson(Map<String, dynamic> json) {
    return SpeechTranscriptResult(
      text: json['text']?.toString() ?? '',
      normalizedText: json['normalized_text']?.toString() ?? '',
      language: json['language']?.toString() ?? 'hinglish',
      confidence: (json['confidence'] as num?)?.toDouble() ?? 0.0,
      emergencyTriggered: json['emergency_triggered'] == true,
      meta: AiMeta.fromJson(_asMap(json['meta'])),
    );
  }

  Map<String, dynamic> toJson() => {
        'text': text,
        'normalized_text': normalizedText,
        'language': language,
        'confidence': confidence,
        'emergency_triggered': emergencyTriggered,
        'meta': meta.toJson(),
      };
}

class ExtractedValue {
  final dynamic value;
  final String? evidence;
  final bool needsConfirmation;

  const ExtractedValue({
    required this.value,
    this.evidence,
    this.needsConfirmation = false,
  });

  factory ExtractedValue.fromJson(Map<String, dynamic> json) {
    return ExtractedValue(
      value: json['value'],
      evidence: json['evidence']?.toString(),
      needsConfirmation: json['needs_confirmation'] == true,
    );
  }

  Map<String, dynamic> toJson() => {
        'value': value,
        if (evidence != null) 'evidence': evidence,
        'needs_confirmation': needsConfirmation,
      };
}

class LoanWhatIfResult {
  final Map<String,dynamic> breakdown;
  final List<Map<String,dynamic>> scenarios;
  final bool needsClarification;
  final String? clarificationField;
  final int? currentBalancePaise;
  final int? projectedBalancePaise;
  final int? emiPaise;
  final int? shortfallPaise;
  final bool? emiAtRisk;
  final String explanation;
  final bool numericVerified;
  final AiMeta meta;

  const LoanWhatIfResult({
    this.breakdown=const {},
    this.scenarios=const [],
    this.needsClarification=false,
    this.clarificationField,
    required this.currentBalancePaise,
    required this.projectedBalancePaise,
    required this.emiPaise,
    required this.shortfallPaise,
    required this.emiAtRisk,
    required this.explanation,
    required this.numericVerified,
    required this.meta,
  });

  factory LoanWhatIfResult.fromJson(Map<String, dynamic> json) {
    final results = json['results'];
    final comp = _asMap(json['combined_result'] ?? json['computed'] ??
        (results is List && results.length==1 ? results.first : null));
    return LoanWhatIfResult(
      breakdown:comp,
      scenarios:results is List ? results.map((r)=>_asMap(r)).toList():const [],
      needsClarification:json['needs_clarification']==true,
      clarificationField:json['clarification_field'] as String?,
      currentBalancePaise:comp['current_balance_paise'] as int?,
      projectedBalancePaise:(comp['projected_balance_paise'] ?? comp['projected_cash_paise']) as int?,
      emiPaise:(comp['upcoming_emi_paise'] ?? comp['emi_paise']) as int?,
      shortfallPaise:comp['shortfall_paise'] as int?,
      emiAtRisk:comp['can_pay_emi'] is bool
          ? comp['can_pay_emi'] == false
          : comp['emi_at_risk'] as bool?,
      explanation: json['explanation']?.toString() ?? '',
      numericVerified: (json['numbers_verified'] ?? json['numeric_verified']) == true,
      meta: AiMeta.fromJson(_asMap(json['meta'])),
    );
  }

  Map<String, dynamic> toJson() => {
        'needs_clarification':needsClarification,
        'clarification_field':clarificationField,
        'results':scenarios,
        'computed': {
          ...breakdown,
          'current_balance_paise': currentBalancePaise,
          'projected_balance_paise': projectedBalancePaise,
          'upcoming_emi_paise': emiPaise,
          'shortfall_paise': shortfallPaise,
          'can_pay_emi': emiAtRisk==null?null:!emiAtRisk!,
        },
        'explanation': explanation,
        'numeric_verified': numericVerified,
        'meta': meta.toJson(),
      };
}

class TeachbackResult {
  final String verdict;
  final String feedback;
  final String? misconception;
  final AiMeta meta;

  const TeachbackResult({
    required this.verdict,
    required this.feedback,
    this.misconception,
    required this.meta,
  });

  factory TeachbackResult.fromJson(Map<String, dynamic> json) {
    return TeachbackResult(
      verdict: json['verdict']?.toString() ?? 'PARTIAL',
      feedback: json['feedback']?.toString() ?? '',
      misconception: json['misconception']?.toString(),
      meta: AiMeta.fromJson(_asMap(json['meta'])),
    );
  }

  Map<String, dynamic> toJson() => {
        'verdict': verdict,
        'feedback': feedback,
        if (misconception != null) 'misconception': misconception,
        'meta': meta.toJson(),
      };
}

class InsuranceIntakeResult {
  final Map<String, dynamic> claimFields;
  final List<String> missingFields;
  final List<String> followUpQuestions;
  final List<Map<String, dynamic>> documentChecklist;
  final String summary;
  final bool isComplete;
  final AiMeta meta;

  const InsuranceIntakeResult({
    required this.claimFields,
    required this.missingFields,
    required this.followUpQuestions,
    required this.documentChecklist,
    required this.summary,
    required this.isComplete,
    required this.meta,
  });

  factory InsuranceIntakeResult.fromJson(Map<String, dynamic> json) {
    return InsuranceIntakeResult(
      claimFields: _asMap(json['claim_fields'] ?? json['extracted_fields']),
      missingFields: _stringList(json['missing_fields']),
      followUpQuestions: _stringList(json['follow_up_questions']),
      documentChecklist: _mapList(json['document_checklist']),
      summary: json['summary']?.toString() ?? '',
      isComplete: json['is_complete'] == true,
      meta: AiMeta.fromJson(_asMap(json['meta'])),
    );
  }

  Map<String, dynamic> toJson() => {
        'claim_fields': claimFields,
        'missing_fields': missingFields,
        'follow_up_questions': followUpQuestions,
        'document_checklist': documentChecklist,
        'summary': summary,
        'is_complete': isComplete,
        'meta': meta.toJson(),
      };
}

class RedFlagSpanModel {
  final String code;
  final String explanation;
  final String matchedText;
  final int startChar;
  final int endChar;

  const RedFlagSpanModel({
    required this.code,
    required this.explanation,
    required this.matchedText,
    required this.startChar,
    required this.endChar,
  });

  factory RedFlagSpanModel.fromJson(Map<String, dynamic> json) {
    return RedFlagSpanModel(
      code: json['code']?.toString() ?? '',
      explanation: json['explanation']?.toString() ?? '',
      matchedText: json['matched_text']?.toString() ?? '',
      startChar: _asInt(json['start_char']),
      endChar: _asInt(json['end_char']),
    );
  }

  Map<String, dynamic> toJson() => {
        'code': code,
        'explanation': explanation,
        'matched_text': matchedText,
        'start_char': startChar,
        'end_char': endChar,
      };
}

class FraudAnalyzeResult {
  /// Strictly one of: HIGH_RISK, SUSPICIOUS, NO_OBVIOUS_INDICATORS, INSUFFICIENT_INFORMATION.
  final String riskTier;
  final String incidentCategory;
  final String scamType;
  final bool emergencyTriggered;
  final List<RedFlagSpanModel> redFlags;
  final String guidance;
  final List<String> nextSteps;
  final String? extractedText;
  final AiMeta meta;

  const FraudAnalyzeResult({
    required this.riskTier,
    required this.incidentCategory,
    required this.scamType,
    required this.emergencyTriggered,
    required this.redFlags,
    required this.guidance,
    required this.nextSteps,
    this.extractedText,
    required this.meta,
  });

  factory FraudAnalyzeResult.fromJson(Map<String, dynamic> json) {
    return FraudAnalyzeResult(
      riskTier: json['risk_tier']?.toString() ?? 'INSUFFICIENT_INFORMATION',
      incidentCategory: json['incident_category']?.toString() ?? 'AMBIGUOUS',
      scamType: json['scam_type']?.toString() ?? 'UNKNOWN',
      emergencyTriggered: json['emergency_triggered'] == true || json['emergency'] == true,
      redFlags: _mapList(json['red_flags']).map(RedFlagSpanModel.fromJson).toList(),
      guidance: json['guidance']?.toString() ?? json['explanation']?.toString() ?? '',
      nextSteps: _stringList(json['next_steps']),
      extractedText: json['extracted_text']?.toString(),
      meta: AiMeta.fromJson(_asMap(json['meta'])),
    );
  }

  Map<String, dynamic> toJson() => {
        'risk_tier': riskTier,
        'incident_category': incidentCategory,
        'scam_type': scamType,
        'emergency_triggered': emergencyTriggered,
        'red_flags': redFlags.map((e) => e.toJson()).toList(),
        'guidance': guidance,
        'next_steps': nextSteps,
        if (extractedText != null) 'extracted_text': extractedText,
        'meta': meta.toJson(),
      };
}

class OfflineEmergencyResult {
  final bool emergency;
  final List<String> matchedCodes;
  final List<String> matchedReasons;
  final String title;
  final String helplineNumber;
  final String cybercrimePortal;
  final List<String> steps;

  const OfflineEmergencyResult({
    required this.emergency,
    required this.matchedCodes,
    required this.matchedReasons,
    required this.title,
    required this.helplineNumber,
    required this.cybercrimePortal,
    required this.steps,
  });

  Map<String, dynamic> toJson() => {
        'emergency': emergency,
        'matched_codes': matchedCodes,
        'matched_reasons': matchedReasons,
        'title': title,
        'helpline_number': helplineNumber,
        'cybercrime_portal': cybercrimePortal,
        'steps': steps,
      };
}

Map<String, dynamic> _asMap(dynamic value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) return Map<String, dynamic>.from(value);
  return const {};
}

List<Map<String, dynamic>> _mapList(dynamic value) {
  if (value is List) {
    return value.whereType<Map>().map((e) => Map<String, dynamic>.from(e)).toList();
  }
  return const [];
}

List<String> _stringList(dynamic value) {
  if (value is List) {
    return value.map((e) => e.toString()).toList();
  }
  return const [];
}

int _asInt(dynamic value) {
  if (value is int) return value;
  if (value is num) return value.toInt();
  return int.tryParse(value?.toString() ?? '') ?? 0;
}
