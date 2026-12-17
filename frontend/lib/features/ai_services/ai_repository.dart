import 'dart:typed_data';

import 'package:saathi/features/ai_services/ai_api_client.dart';
import 'package:saathi/features/ai_services/models/ai_models.dart';
import 'package:saathi/features/ai_services/offline_emergency_service.dart';

/// Typed repository for all `/api/v1/ai/...` endpoints plus offline emergency support.
class AiRepository {
  final AiApiClient _client;
  final OfflineEmergencyService _offlineEmergency;

  AiRepository({
    AiApiClient? client,
    OfflineEmergencyService? offlineEmergency,
  })  : _client = client ?? AiApiClient(),
        _offlineEmergency = offlineEmergency ?? OfflineEmergencyService();

  Future<Map<String, dynamic>> getCapabilities() {
    return _client.getJson('/ai/capabilities');
  }

  Future<IntentRouteResult> routeIntent({
    required String text,
    String language = 'auto',
    String? approach,
  }) async {
    final json = await _client.postJson('/ai/intent/route', body: {
      'text': text,
      'language': language,
      if (approach != null) 'approach': approach,
    });
    return IntentRouteResult.fromJson(json);
  }

  Future<SpeechTranscriptResult> transcribeAudio({
    required Uint8List audioBytes,
    required String filename,
    String languageHint = 'auto',
  }) async {
    final json = await _client.postMultipart(
      '/ai/speech/transcribe',
      fileField: 'audio',
      bytes: audioBytes,
      filename: filename,
      fields: {'language_hint': languageHint},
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
    return _client.postJson('/ai/loan/kfs/extract', body: {
      'text': text,
      'language': language,
      if (approach != null) 'approach': approach,
    });
  }

  Future<Map<String, dynamic>> explainLoan({
    required Map<String, dynamic> kfsFields,
    String? question,
    String language = 'hinglish',
  }) {
    return _client.postJson('/ai/loan/explain', body: {
      'kfs_fields': kfsFields,
      if (question != null) 'question': question,
      'language': language,
    });
  }

  Future<LoanWhatIfResult> simulateLoanWhatIf({
    required String query,
    String language = 'hinglish',
    String? userId,
    Map<String, dynamic>? overrides,
  }) async {
    final json = await _client.postJson('/ai/loan/whatif', body: {
      'query': query,
      'language': language,
      if (userId != null) 'user_id': userId,
      if (overrides != null) 'overrides': overrides,
    });
    return LoanWhatIfResult.fromJson(json);
  }

  Future<Map<String, dynamic>> getTeachbackQuestion({
    required Map<String, dynamic> kfsFields,
    String language = 'hinglish',
  }) {
    return _client.postJson('/ai/loan/teachback/question', body: {
      'kfs_fields': kfsFields,
      'language': language,
    });
  }

  Future<TeachbackResult> gradeLoanTeachback({
    required String questionId,
    required String userAnswer,
    String language = 'hinglish',
  }) async {
    final json = await _client.postJson('/ai/loan/teachback/grade', body: {
      'question_id': questionId,
      'user_answer': userAnswer,
      'language': language,
    });
    return TeachbackResult.fromJson(json);
  }

  Future<Map<String, dynamic>> verifyComprehension({
    required String topic,
    required String question,
    required String userAnswer,
    String language = 'hinglish',
  }) {
    return _client.postJson('/ai/verify/question', body: {
      'topic': topic,
      'question': question,
      'user_answer': userAnswer,
      'language': language,
    });
  }

  Future<InsuranceIntakeResult> runInsuranceIntake({
    required String utterance,
    String language = 'hinglish',
    Map<String, dynamic>? priorState,
    int turnCount = 1,
    String? approach,
  }) async {
    final json = await _client.postJson('/ai/insurance/intake', body: {
      'utterance': utterance,
      'language': language,
      if (priorState != null) 'prior_state': priorState,
      'turn_count': turnCount,
      if (approach != null) 'approach': approach,
    });
    return InsuranceIntakeResult.fromJson(json);
  }

  Future<Map<String, dynamic>> getInsuranceChecklist({
    required Map<String, dynamic> claimFields,
    String language = 'hinglish',
  }) {
    return _client.postJson('/ai/insurance/checklist', body: {
      'claim_fields': claimFields,
      'language': language,
    });
  }

  Future<Map<String, dynamic>> getInsuranceSummary({
    required Map<String, dynamic> claimFields,
    String language = 'hinglish',
  }) {
    return _client.postJson('/ai/insurance/summary', body: {
      'claim_fields': claimFields,
      'language': language,
    });
  }

  Future<FraudAnalyzeResult> analyzeFraudText({
    required String text,
    String language = 'auto',
    String? approach,
  }) async {
    final json = await _client.postJson('/ai/fraud/analyze', body: {
      'text': text,
      'language': language,
      if (approach != null) 'approach': approach,
    });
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
      fields: {
        'language': language,
        if (approach != null) 'approach': approach,
      },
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
    Map<String, dynamic>? priorFields,
  }) {
    return _client.postJson('/ai/fraud/complaint/extract', body: {
      'utterance': utterance,
      'language': language,
      if (priorFields != null) 'prior_fields': priorFields,
    });
  }

  Future<Map<String, dynamic>> draftFraudComplaint({
    required Map<String, dynamic> fields,
    String language = 'hinglish',
  }) {
    return _client.postJson('/ai/fraud/complaint/draft', body: {
      'fields': fields,
      'language': language,
    });
  }

  Future<Map<String, dynamic>> getFraudQuiz({String language = 'hinglish'}) {
    return _client.getJson('/ai/fraud/quiz', queryParameters: {'language': language});
  }

  Future<Map<String, dynamic>> submitFraudQuiz({
    required String questionId,
    required String selectedOption,
    String language = 'hinglish',
  }) {
    return _client.postJson('/ai/fraud/quiz', body: {
      'question_id': questionId,
      'selected_option': selectedOption,
      'language': language,
    });
  }

  Future<Map<String, dynamic>> simulateTwinImpact({
    required int incomeChangePaise,
    String language = 'hinglish',
  }) {
    return _client.postJson('/ai/twin/impact', body: {
      'income_change_paise': incomeChangePaise,
      'language': language,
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
