import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';
import 'package:saathi/app/app.dart';
import 'package:saathi/core/storage/local_db.dart';
import 'package:saathi/core/storage/local_db_web.dart';
import 'package:saathi/core/storage/local_prefs.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  testWidgets(
    'Onboarding language selection, navigation shell, and Speak modal work offline',
    (WidgetTester tester) async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();

      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            sharedPreferencesProvider.overrideWithValue(prefs),
            localDatabaseProvider.overrideWithValue(InMemoryWebLocalDatabase()),
          ],
          child: const SaathiApp(),
        ),
      );

      // Wait for Splash delay (600ms) -> Onboarding
      await tester.pump(const Duration(milliseconds: 700));
      await tester.pumpAndSettle();

      expect(find.text('Welcome to Saathi'), findsOneWidget);
      expect(find.text('Hinglish (Hindi + English)'), findsOneWidget);

      // Select Hindi and verify localized title updates
      await tester.tap(find.text('हिन्दी'));
      await tester.pumpAndSettle();
      expect(find.text('साथी में आपका स्वागत है'), findsOneWidget);
      expect(prefs.getString('saathi_language'), 'hi');

      // Switch back to English for assertions and continue to Home
      await tester.tap(find.text('English').first);
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Continue to Saathi'));
      await tester.tap(find.text('Continue to Saathi'));
      await tester.pumpAndSettle();

      // Home screen renders Ramesh Kumar offline fallback & 3 modules
      expect(find.text('Namaste, Ramesh Kumar'), findsOneWidget);
      expect(find.text('Emergency Fraud Help (1930)'), findsOneWidget);
      expect(find.text('Understand Loan'), findsOneWidget);
      await tester.scrollUntilVisible(find.text('Saathi Suraksha'), 200);
      expect(find.text('Accident Claim'), findsOneWidget);
      expect(find.text('Saathi Suraksha'), findsOneWidget);

      // Switch to My Cases tab
      await tester.tap(find.text('My Cases'));
      await tester.pumpAndSettle();
      expect(find.text('SAATHI-FRD-3001'), findsOneWidget);

      // Switch to Suraksha tab
      await tester.tap(find.text('Suraksha'));
      await tester.pumpAndSettle();
      expect(find.text('AI Scam Checker'), findsOneWidget);

      // Switch to Profile tab
      await tester.tap(find.text('Profile'));
      await tester.pumpAndSettle();
      await tester.scrollUntilVisible(find.text('Reset Demo Data'), 200);
      expect(find.text('Reset Demo Data'), findsOneWidget);

      // Open central Speak modal via mic icon
      await tester.tap(find.byIcon(LucideIcons.mic));
      await tester.pumpAndSettle();
      expect(find.text('Speak or Type with Saathi'), findsOneWidget);
      expect(find.byType(TextField), findsOneWidget);
    },
  );
}
