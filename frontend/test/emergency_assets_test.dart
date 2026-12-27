import 'package:flutter_test/flutter_test.dart';
import 'package:saathi/features/ai_services/offline_emergency_service.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  test('Routine terms do not hide a reported credential compromise', () async {
    final service = OfflineEmergencyService();
    final result = await service.evaluate(
      'UPI payment failed at the shop. I shared my OTP with a caller.',
      language: 'en',
    );
    expect(result.emergency, isTrue);
    expect(result.matchedCodes, contains('SHARED_OTP_OR_PIN'));
  });
  test('Emergency guidance loads from the real bundled translations', () async {
    final service = OfflineEmergencyService();
    final titles = <String>{};
    for (final sample in {
      'en': 'Unauthorized transaction',
      'hi': 'खाते से पैसे कट गए',
      'mr': 'खात्यातून पैसे गेले',
    }.entries) {
      final result = await service.evaluate(sample.value, language: sample.key);
      expect(result.emergency, isTrue);
      expect(result.steps, isNotEmpty);
      titles.add(result.title);
    }
    expect(titles, hasLength(3));
  });
}
