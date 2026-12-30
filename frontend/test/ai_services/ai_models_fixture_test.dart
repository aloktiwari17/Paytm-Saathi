import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:saathi/features/ai_services/models/ai_models.dart';

Map<String, dynamic> _loadFixture(String name) {
  final file = File('test/ai_services/fixtures/$name');
  return jsonDecode(file.readAsStringSync()) as Map<String, dynamic>;
}

void main() {
  group('Real backend JSON fixture parsing', () {
    test('parses intent_route.json into IntentRouteResult', () {
      final res = IntentRouteResult.fromJson(_loadFixture('intent_route.json'));
      expect(res.intent, isNotEmpty);
      expect(res.meta.approach, isNotEmpty);
    });

    test('parses fraud_analyze_high_risk.json into FraudAnalyzeResult', () {
      final res =
          FraudAnalyzeResult.fromJson(_loadFixture('fraud_analyze_high_risk.json'));
      expect(res.riskTier, 'HIGH_RISK');
      expect(res.meta.approach, isNotEmpty);
    });

    test('parses fraud_analyze_legit.json into FraudAnalyzeResult', () {
      final res =
          FraudAnalyzeResult.fromJson(_loadFixture('fraud_analyze_legit.json'));
      expect(res.riskTier, 'NO_OBVIOUS_INDICATORS');
    });

    test('parses loan_whatif.json into LoanWhatIfResult', () {
      final res = LoanWhatIfResult.fromJson(_loadFixture('loan_whatif.json'));
      expect(res.emiPaise, 270000);
      expect(res.currentBalancePaise, 340000);
      expect(res.projectedBalancePaise, 85000);
      expect(res.explanation, isNotEmpty);
    });

    test('parses loan_teachback_grade.json into TeachbackResult', () {
      final res =
          TeachbackResult.fromJson(_loadFixture('loan_teachback_grade.json'));
      expect(res.verdict, isNotEmpty);
    });

    test('parses insurance_intake.json into InsuranceIntakeResult', () {
      final res =
          InsuranceIntakeResult.fromJson(_loadFixture('insurance_intake.json'));
      expect(res.meta.approach, isNotEmpty);
    });

    test('parses capabilities.json and verifies benchmarked flag presence', () {
      final cap = _loadFixture('capabilities.json');
      expect(cap['benchmark_summary_hash'], isA<String>());
      final approaches = cap['selected_approaches'] as Map<String, dynamic>;
      expect(approaches['fraud_text'], isA<Map<String, dynamic>>());
      expect(approaches['fraud_text'].containsKey('benchmarked'), isTrue);
    });
  });
}
