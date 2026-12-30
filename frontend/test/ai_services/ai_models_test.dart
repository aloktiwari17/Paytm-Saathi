import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:saathi/features/ai_services/models/ai_models.dart';
import 'package:saathi/features/ai_services/offline_emergency_service.dart';

void main() {
  group('AI Service Models JSON parsing', () {
    test('IntentRouteResult round-trips cleanly', () {
      final raw = {
        'intent': 'FRAUD_CHECK',
        'pillar': 'fraud',
        'detected_language': 'hinglish',
        'confidence': 0.94,
        'emergency_triggered': false,
        'meta': {
          'provider': 'mock',
          'model': 'mock-v1',
          'approach': 'rules',
          'degraded': false,
          'is_mock': true,
          'is_simulated': true,
          'latency_ms': 1.2,
          'redactions': ['OTP'],
        },
      };

      final parsed = IntentRouteResult.fromJson(raw);
      expect(parsed.intent, 'FRAUD_CHECK');
      expect(parsed.pillar, 'fraud');
      expect(parsed.meta.isSimulated, true);
      expect(parsed.meta.redactions, ['OTP']);
      expect(parsed.toJson()['intent'], 'FRAUD_CHECK');
    });

    test('LoanWhatIfResult parses nested computed paise values', () {
      final raw = {
        'computed': {
          'baseline_cash_paise': 340000,
          'projected_cash_paise': 220000,
          'emi_paise': 270000,
          'shortfall_paise': 50000,
          'emi_at_risk': true,
        },
        'explanation': 'Aapke paas ₹2,200 bachenge aur ₹500 kam pad sakte hain.',
        'numeric_verified': true,
        'meta': {
          'provider': 'deterministic',
          'model': 'W1',
          'approach': 'W1',
          'degraded': false,
          'is_mock': false,
          'is_simulated': true,
          'latency_ms': 0.1,
        },
      };

      final parsed = LoanWhatIfResult.fromJson(raw);
      expect(parsed.currentBalancePaise, isNull);
      expect(parsed.projectedBalancePaise, 220000);
      expect(parsed.emiPaise, 270000);
      expect(parsed.shortfallPaise, 50000);
      expect(parsed.emiAtRisk, true);
      expect(parsed.numericVerified, true);
    });

    test('Confirmed funds stay separate from projections and unknown risk', () {
      final parsed = LoanWhatIfResult.fromJson({
        'results': [
          {
            'current_balance_paise': 73000,
            'projected_balance_paise': 260000,
            'upcoming_emi_paise': 230000,
            'can_pay_emi': true,
            'emi_at_risk': true,
          },
        ],
      });
      expect(parsed.currentBalancePaise, 73000);
      expect(parsed.projectedBalancePaise, 260000);
      expect(parsed.emiAtRisk, isFalse);
      expect(LoanWhatIfResult.fromJson({'needs_clarification': true}).emiAtRisk, isNull);
    });

    test('FraudAnalyzeResult preserves tier enum and red flags without probabilities', () {
      final raw = {
        'risk_tier': 'HIGH_RISK',
        'incident_category': 'ATTEMPTED_SCAM',
        'scam_type': 'QR_COLLECT_REQUEST',
        'emergency_triggered': false,
        'red_flags': [
          {
            'code': 'QR_FOR_RECEIVING_MONEY',
            'explanation': 'Never scan QR to receive money.',
            'matched_text': 'QR code scan karo',
            'start_char': 10,
            'end_char': 27,
          }
        ],
        'guidance': 'Do not scan this QR code.',
        'next_steps': ['Block sender', 'Report inside app'],
        'meta': {
          'provider': 'deterministic',
          'model': 'F1',
          'approach': 'F1',
          'degraded': false,
          'is_mock': false,
          'is_simulated': true,
          'latency_ms': 0.2,
        },
      };

      final parsed = FraudAnalyzeResult.fromJson(raw);
      expect(parsed.riskTier, 'HIGH_RISK');
      expect(parsed.redFlags.length, 1);
      expect(parsed.redFlags.first.code, 'QR_FOR_RECEIVING_MONEY');
    });
  });

  group('OfflineEmergencyService', () {
    test('detects Hinglish and Romanized Marathi emergency triggers strictly offline', () {
      final triggersFile = File('assets/data/emergency_triggers.json');
      final guidanceFile = File('assets/data/emergency_guidance.json');
      final triggersJson = jsonDecode(triggersFile.readAsStringSync()) as Map<String, dynamic>;
      final guidanceJson = jsonDecode(guidanceFile.readAsStringSync()) as Map<String, dynamic>;

      final svc = OfflineEmergencyService();
      final hit1 = svc.evaluateFromMaps(
        text: 'Scammer ko ₹8,000 bhej diye bonus ke chakkar mein ab number band hai',
        triggersJson: triggersJson,
        guidanceJson: guidanceJson,
        language: 'hinglish',
      );
      expect(hit1.emergency, true);
      expect(hit1.helplineNumber, '1930');
      expect(hit1.cybercrimePortal, contains('cybercrime.gov.in'));

      final hit2 = svc.evaluateFromMaps(
        text: 'Majhe paise ₹8,000 khatyatun parvangishivay kaple gele',
        triggersJson: triggersJson,
        guidanceJson: guidanceJson,
        language: 'mr',
      );
      expect(hit2.emergency, true);

      final benign = svc.evaluateFromMaps(
        text: 'Zomato weekly payout of ₹5,950 credited to my bank account',
        triggersJson: triggersJson,
        guidanceJson: guidanceJson,
        language: 'en',
      );
      expect(benign.emergency, false);
    });
  });
}
