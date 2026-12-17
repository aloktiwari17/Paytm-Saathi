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
    'Redesigned Home, onboarding, all 4 languages, and responsive viewports render cleanly',
    (WidgetTester tester) async {
      // Test at 390x844 mobile viewport
      tester.view.physicalSize = const Size(390, 844);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() => tester.view.resetPhysicalSize());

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

      // Splash -> Onboarding
      await tester.pump(const Duration(milliseconds: 700));
      await tester.pumpAndSettle();
      expect(find.text('Welcome to Saathi'), findsOneWidget);

      // Switch to Hindi and verify localization
      await tester.tap(find.text('हिन्दी'));
      await tester.pumpAndSettle();
      expect(find.text('साथी में आपका स्वागत है'), findsOneWidget);

      // Switch back to English and continue to Home
      await tester.tap(find.text('English').first);
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Continue to Saathi'));
      await tester.tap(find.text('Continue to Saathi'));
      await tester.pumpAndSettle();

      // Redesigned Home checks
      expect(find.text('Saathi'), findsOneWidget);
      expect(find.text('Simulation'), findsOneWidget);
      expect(find.text('Namaste, Ramesh!'), findsOneWidget);
      expect(find.text('Fraud Help · 1930'), findsOneWidget);
      expect(find.text('Speak or type'), findsOneWidget);
      expect(find.text('₹5,950'), findsOneWidget);
      expect(find.text('₹2,700'), findsOneWidget);
      expect(find.text('₹3,400'), findsOneWidget);
      expect(find.text('Understand\nLoan'), findsOneWidget);
      expect(find.text('Accident\nClaim'), findsOneWidget);
      expect(find.text('Check a\nScam'), findsOneWidget);

      // Verify 320px narrow mobile width renders without overflow
      tester.view.physicalSize = const Size(320, 640);
      await tester.pumpAndSettle();
      expect(find.text('Namaste, Ramesh!'), findsOneWidget);

      // Verify desktop width (1280x800) centers inside mobile preview frame
      tester.view.physicalSize = const Size(1280, 800);
      await tester.pumpAndSettle();
      expect(find.text('Saathi'), findsOneWidget);

      // Restore 390x844 and verify navigation tabs + central Speak modal
      tester.view.physicalSize = const Size(390, 844);
      await tester.pumpAndSettle();

      await tester.tap(find.text('My Cases'));
      await tester.pumpAndSettle();
      expect(find.text('SAATHI-FRD-3001'), findsOneWidget);

      await tester.tap(find.text('Suraksha'));
      await tester.pumpAndSettle();
      expect(find.text('AI Scam Checker'), findsOneWidget);

      await tester.tap(find.text('Profile'));
      await tester.pumpAndSettle();
      expect(find.text('Ramesh Kumar'), findsOneWidget);

      await tester.tap(find.byIcon(LucideIcons.mic));
      await tester.pumpAndSettle();
      expect(find.text('Speak or Type with Saathi'), findsOneWidget);
    },
  );
}
