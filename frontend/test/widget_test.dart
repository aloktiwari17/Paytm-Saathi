import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:saathi/app/dashboard_shell.dart';
import 'package:saathi/features/home/dashboard.dart';
import 'package:saathi/features/home/cash_flow.dart';
import 'package:saathi/app/router.dart';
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

      FlutterSecureStorage.setMockInitialValues({});
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();

      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            sharedPreferencesProvider.overrideWithValue(prefs),
            dashboardReadProvider.overrideWithValue(
              (path) async => path == '/cases'
                  ? {'items': []}
                  : {
                      'profile': {
                        'revision': 1,
                        'name': 'Ramesh Kumar',
                        'source': 'synthetic_sample',
                      },
                      'snapshot': {
                        'as_of': '2026-12-25',
                        'due': '2026-12-30',
                        'emi_paise': 270000,
                      },
                      'plan': {
                        'balance': 3400,
                        'workdays': 0,
                        'income': 850,
                        'cost': 200,
                        'bills': 0,
                      },
                      'days': [
                        for (var i = 0; i < 7; i++)
                          {'income_paise': 85000, 'expenses_paise': 20000},
                      ],
                    },
            ),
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

      for (final label in ['मराठी', 'Hinglish (Hindi + English)']) {
        await tester.ensureVisible(find.text(label).first);
        await tester.tap(find.text(label).first);
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);
      }
      // Switch back to English and continue to Home
      await tester.ensureVisible(find.text('English').first);
      await tester.tap(find.text('English').first);
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Continue to Saathi'));
      await tester.tap(find.text('Continue to Saathi'));
      await tester.pumpAndSettle();

      // Verify the mounted dashboard with deterministic read-only data.
      final router = ProviderScope.containerOf(
        tester.element(find.byType(Dashboard)),
        listen: false,
      ).read(routerProvider);
      for (final size in [
        const Size(390, 844),
        const Size(320, 640),
        const Size(1280, 800),
      ]) {
        tester.view.physicalSize = size;
        await tester.pumpAndSettle();
        expect(find.byType(SafarLogo), findsOneWidget);
        expect(find.textContaining('Ramesh'), findsOneWidget);
        expect(find.text('₹3,400'), findsOneWidget);
        expect(find.textContaining('₹2,700'), findsOneWidget);
        expect(find.text('File a claim'), findsOneWidget);
        expect(find.text('Check a message'), findsOneWidget);
        expect(find.text('Report fraud'), findsOneWidget);
        expect(find.text('Explain loan'), findsOneWidget);
        expect(tester.takeException(), isNull);
      }
      await tester.ensureVisible(find.byType(CashFlow));
      await tester.pumpAndSettle();
      expect(find.text('₹5,950'), findsOneWidget);
      tester.view.physicalSize = const Size(390, 844);
      await tester.pumpAndSettle();
      await tester.tap(find.text('My cases'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 500));
      expect(find.text('Saved cases'), findsOneWidget);
      await tester.tap(find.text('Fraud'));
      await tester.pumpAndSettle();
      expect(find.text('Check a message'), findsOneWidget);
      expect(find.textContaining('1930'), findsOneWidget);
      router.go('/cases');
      await tester.pumpAndSettle();
      expect(find.text('SAATHI-FRD-3001'), findsOneWidget);
      router.go('/profile');
      await tester.pumpAndSettle();
      expect(find.textContaining('Ramesh Kumar'), findsOneWidget);
      await tester.tap(find.text('Ask Saathi'));
      await tester.pumpAndSettle();
      expect(find.text('Speak or Type with Saathi'), findsOneWidget);
    },
  );
}
