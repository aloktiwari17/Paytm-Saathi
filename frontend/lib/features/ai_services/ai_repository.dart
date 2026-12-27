import 'dart:typed_data';

import 'package:saathi/features/ai_services/ai_api_client.dart';
import 'package:saathi/features/ai_services/models/ai_models.dart';
import 'package:saathi/features/ai_services/offline_emergency_service.dart';

/// Typed repository for all `/api/v1/ai/...` endpoints plus offline emergency support.
///
/// Every JSON request body strictly matches the backend Pydantic schemas (`extra="forbid"`),
/// and optional approach overrides are passed via the `X-Saathi-Approach` HTTP header.
class AiRepository {
  final AiApiClient _client;
  final OfflineEmergencyService _offlineEmergency;

  AiRepository({
    AiApiClient? client,
    OfflineEmergencyService? offlineEmergency,
  })  : _client = client ?? AiApiClient(),
        _offlineEmergency = offlineEmergency ?? OfflineEmergencyService();

  Map<String, dynamic>? _approachHeaders(String? approach) =>
      approach != null ? {'X-Saathi-Approach': approach} : null;

  Future<Map<String, dynamic>> getCapabilities() {
    return _client.getJson('/ai/capabilities');
  }

  Future<IntentRouteResult> routeIntent({
    required String utterance,
    String language = 'auto',
    String? approach,
  }) async {
    final json = await _client.postJson(
      '/ai/intent/route',
      body: {
        'utterance': utterance,
        'language': language,
      },
      headers: _approachHeaders(approach),
    );
    return IntentRouteResult.fromJson(json);
  }

  Future<SpeechTranscriptResult> transcribeAudio({
    required Uint8List audioBytes,
    required String filename,
    String languageHint = 'auto',
    String? approach,
  }) async {
    final json = await _client.postMultipart(
      '/ai/speech/transcribe',
      fileField: 'audio',
      bytes: audioBytes,
      filename: filename,
      fields: {'language_hint': languageHint},
      headers: _approachHeaders(approach),
    );
    return SpeechTranscriptResult.fromJson(json);
  }

  Future<Uint8List> synthesizeSpeech({
    required String text,
    String language = 'hinglish',
  }) {
    return _client.postForBytes('/ai/speech/synthesize', body: {
      'text': text,
      'language': language,
    });
  }

  Future<Map<String, dynamic>> extractLoanKfs({
    required String text,
    String language = 'hinglish',
    String? approach,
  }) {
    return _client.postJson(
      '/ai/loan/kfs/extract',
      body: {
        'text': text,
        'language': language,
      },
      headers: _approachHeaders(approach),
    );
  }

  Future<Map<String, dynamic>> explainLoan({
    required Map<String, dynamic> verifiedFacts,
    String language = 'hinglish',
    String? approach,
  }) {
    return _client.postJson(
      '/ai/loan/explain',
      body: {
        'verified_facts': verifiedFacts,
        'language': language,
      },
      headers: _approachHeaders(approach),
    );
  }

  Future<LoanWhatIfResult> simulateLoanWhatIf({
    required String utterance,
    String language = 'hinglish',
    int? upcomingEmiPaise,
    int? currentBalancePaise,
    bool balanceConfirmed=false,
    bool excludesTargetEmi=false,
    String estimateSource='rider_estimate',
    String? dueDate,
    int? plannedWorkdays,
    int? incomePerWorkdayPaise,
    int? workdayExpensesPaise,
    int? nonworkdayExpensesPaise,
    int? otherIncomePaise,
    int? otherObligationsPaise,
    String? approach,
  }) async {
    final json = await _client.postJson(
      '/ai/loan/whatif',
      body: {
        'utterance': utterance,
        'language': language,
        'balance_confirmed':balanceConfirmed,
        'excludes_target_emi':excludesTargetEmi,
        'estimate_source':estimateSource,
        if (upcomingEmiPaise != null) 'upcoming_emi_paise':upcomingEmiPaise,
        if (dueDate != null) 'due_date':dueDate,
        if (currentBalancePaise != null) 'current_balance_paise':currentBalancePaise,
        if (plannedWorkdays != null) 'planned_workdays':plannedWorkdays,
        if (incomePerWorkdayPaise != null) 'income_per_workday_paise':incomePerWorkdayPaise,
        if (workdayExpensesPaise != null) 'workday_expenses_paise':workdayExpensesPaise,
        if (nonworkdayExpensesPaise != null) 'nonworkday_expenses_paise':nonworkdayExpensesPaise,
        if (otherIncomePaise != null) 'other_income_paise':otherIncomePaise,
        if (otherObligationsPaise != null) 'other_obligations_paise':otherObligationsPaise,
      },
      headers: _approachHeaders(approach),
    );
    return LoanWhatIfResult.fromJson(json);
  }

  Future<Map<String, dynamic>> getTeachbackQuestion({
    required Map<String, dynamic> verifiedFacts,
    String language = 'hinglish',
  }) {
    return _client.postJson('/ai/loan/teachback/question', body: {
      'verified_facts': verifiedFacts,
      'language': language,
    });
  }

  Future<TeachbackResult> gradeLoanTeachback({
    required String userAnswer,
    required List<Map<String, dynamic>> expectedItems,
    String language = 'hinglish',
    String? approach,
  }) async {
    final json = await _client.postJson(
      '/ai/loan/teachback/grade',
      body: {
        'user_answer': userAnswer,
        'expected_items': expectedItems,
        'language': language,
      },
      headers: _approachHeaders(approach),
    );
    return TeachbackResult.fromJson(json);
  }

  Future<Map<String, dynamic>> verifyComprehension({
    required String module,
    required Map<String, dynamic> context,
    String language = 'hinglish',
  }) {
    return _client.postJson('/ai/verify/question', body: {
      'module': module,
      'context': context,
      'language': language,
    });
  }

  Future<InsuranceIntakeResult> runInsuranceIntake({
    required String utterance,
    String language = 'hinglish',
    Map<String, dynamic>? currentForm,
    int turnIndex = 0,
    String source = 'typed',
    String? referenceNowIst,
    String? approach,
  }) async {
    final json = await _client.postJson(
      '/ai/insurance/intake',
      body: {
        'utterance': utterance,
        'language': language,
        if (currentForm != null) 'current_form': currentForm,
        'turn_index': turnIndex,
        'source': source,
        if (referenceNowIst != null) 'reference_now_ist': referenceNowIst,
      },
      headers: _approachHeaders(approach),
    );
    return InsuranceIntakeResult.fromJson(json);
  }

  Future<Map<String, dynamic>> getInsuranceChecklist({
    required Map<String, dynamic> form,
    String language = 'hinglish',
  }) {
    return _client.postJson('/ai/insurance/checklist', body: {
      'form': form,
      'language': language,
    });
  }

  Future<Map<String, dynamic>> getInsuranceSummary({
    required Map<String, dynamic> form,
    String language = 'hinglish',
  }) {
    return _client.postJson('/ai/insurance/summary', body: {
      'form': form,
      'language': language,
    });
  }

  Future<FraudAnalyzeResult> analyzeFraudText({
    required String text,
    String language = 'auto',
    String source = 'typed',
    String? approach,
  }) async {
    final json = await _client.postJson(
      '/ai/fraud/analyze',
      body: {
        'text': text,
        'language': language,
        'source': source,
      },
      headers: _approachHeaders(approach),
    );
    return FraudAnalyzeResult.fromJson(json);
  }

  Future<FraudAnalyzeResult> analyzeFraudScreenshot({
    required Uint8List imageBytes,
    required String filename,
    String language = 'auto',
    String? approach,
  }) async {
    final json = await _client.postMultipart(
      '/ai/fraud/screenshot',
      fileField: 'image',
      bytes: imageBytes,
      filename: filename,
      fields: {'language': language},
      headers: _approachHeaders(approach),
    );
    return FraudAnalyzeResult.fromJson(json);
  }

  Future<Map<String, dynamic>> getEmergencyContent({String language = 'hinglish'}) {
    return _client.getJson(
      '/ai/fraud/emergency-content',
      queryParameters: {'language': language},
    );
  }

  Future<Map<String, dynamic>> extractFraudComplaint({
    required String utterance,
    String language = 'hinglish',
    Map<String, dynamic>? currentForm,
    int turnIndex = 0,
    String? referenceNowIst,
    String? approach,
  }) {
    return _client.postJson(
      '/ai/fraud/complaint/extract',
      body: {
        'utterance': utterance,
        'language': language,
        if (currentForm != null) 'current_form': currentForm,
        'turn_index': turnIndex,
        if (referenceNowIst != null) 'reference_now_ist': referenceNowIst,
      },
      headers: _approachHeaders(approach),
    );
  }

  Future<Map<String, dynamic>> draftFraudComplaint({
    required Map<String, dynamic> form,
    String language = 'hinglish',
    String? complainantName,
    String? approach,
  }) {
    return _client.postJson(
      '/ai/fraud/complaint/draft',
      body: {
        'form': form,
        'language': language,
        if (complainantName != null) 'complainant_name': complainantName,
      },
      headers: _approachHeaders(approach),
    );
  }

  Future<Map<String, dynamic>> getFraudQuiz({String language = 'hinglish'}) {
    return _client.getJson(
      '/ai/fraud/quiz',
      queryParameters: {'language': language},
    );
  }

  Future<Map<String, dynamic>> generateFraudQuiz({
    String language = 'hinglish',
    int count = 3,
    String? scamType,
    bool useLlmParaphrase = false,
  }) {
    return _client.postJson('/ai/fraud/quiz', body: {
      'language': language,
      'count': count,
      if (scamType != null) 'scam_type': scamType,
      'use_llm_paraphrase': useLlmParaphrase,
    });
  }

  Future<Map<String, dynamic>> simulateTwinImpact({
    required bool userConsented,
    required int fraudLossPaise,
    required bool lossAlreadyInBalance,
    required int missedPlannedWorkdays,
    required Map<String,dynamic> confirmedPlan,
    String language = 'hinglish',
  }) {
    return _client.postJson('/ai/twin/impact', body: {
      ...confirmedPlan,
      'user_consented':userConsented,
      'fraud_loss_paise':fraudLossPaise,
      'loss_already_in_balance':lossAlreadyInBalance,
      'missed_planned_workdays':missedPlannedWorkdays,
      'language':language,
    });
  }

  /// Always evaluates locally from bundled JSON assets without network or LLM.
  Future<OfflineEmergencyResult> checkEmergencyOffline(
    String text, {
    String language = 'hinglish',
  }) {
    return _offlineEmergency.evaluate(text, language: language);
  }
}
