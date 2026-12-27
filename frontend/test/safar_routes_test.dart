import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:saathi/app/app.dart';
import 'package:saathi/app/router.dart';
import 'package:saathi/app/dashboard_shell.dart';
import 'package:saathi/core/storage/local_prefs.dart';
import 'package:saathi/core/storage/local_db.dart';
import 'package:saathi/core/storage/local_db_web.dart';
import 'package:saathi/features/home/dashboard.dart';

Future<dynamic> fixture(String path) async {
  if (path == '/cases') {
    return {
      'items': [
        {
          'kind': 'claim',
          'state': 'draft',
          'updated_at': '2026-12-24T04:30:00Z',
          'route': '/insurance',
        },
        {
          'kind': 'loan',
          'state': 'review',
          'updated_at': '2026-12-23T04:30:00Z',
          'route': '/loan',
        },
      ],
    };
  }
  if (path != '/me/dashboard') throw ArgumentError(path);
  return {
    'profile': {'name': 'Ravi', 'revision': 1, 'source': 'synthetic_sample'},
    'snapshot': {
      'as_of': '2026-12-25',
      'due': '2026-12-30',
      'emi_paise': 430000,
    },
    'plan': {
      'balance': 2000,
      'workdays': 4,
      'income': 1000,
      'cost': 250,
      'bills': 1200,
    },
    'days': [
      for (var i = 0; i < 30; i++)
        {
          'income_paise': 60000 + i % 7 * 8500,
          'expenses_paise': 22000 + i % 4 * 3800,
        },
    ],
  };
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  setUpAll(() async {
    for (final pair in {
      'DM Sans': 'DMSans',
      'Yatra One': 'YatraOne-Regular',
      'Noto Devanagari': 'Noto',
    }.entries) {
      await (FontLoader(
        pair.key,
      )..addFont(rootBundle.load('assets/saathi/${pair.value}.ttf'))).load();
    }
    await (FontLoader(
      'MaterialIcons',
    )..addFont(rootBundle.load('fonts/MaterialIcons-Regular.otf'))).load();
    await (FontLoader('packages/lucide_icons_flutter/Lucide')..addFont(
          rootBundle.load('packages/lucide_icons_flutter/assets/lucide.ttf'),
        ))
        .load();
  });
  testWidgets(
    'Real dashboard shell, masking, route headings and local preview',
    (tester) async {
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      tester.view.physicalSize = const Size(390, 844);
      FlutterSecureStorage.setMockInitialValues({});
      SharedPreferences.setMockInitialValues({
        'saathi_onboarding_done': true,
        'saathi_language': 'en',
      });
      final prefs = await SharedPreferences.getInstance();
      final container = ProviderContainer(
        overrides: [
          sharedPreferencesProvider.overrideWithValue(prefs),
          localDatabaseProvider.overrideWithValue(InMemoryWebLocalDatabase()),
          dashboardReadProvider.overrideWithValue(fixture),
        ],
      );
      addTearDown(container.dispose);
      final key = GlobalKey();
      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: RepaintBoundary(key: key, child: const SaathiApp()),
        ),
      );
      await tester.pump(const Duration(milliseconds: 700));
      await tester.pumpAndSettle();
      Future<void> capture(String name) async {
        if (!const bool.fromEnvironment('SAFAR_PREVIEWS')) return;
        final boundary =
            key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
        await tester.runAsync(() async {
          final image = await boundary.toImage();
          final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
          await Directory('build/safar').create(recursive: true);
          await File('build/safar/$name.png')
              .writeAsBytes(bytes!.buffer.asUint8List());
          image.dispose();
        });
      }

      for (final src in ['road', 'spots']) {
        final context = tester.element(find.byType(Dashboard));
        await tester.runAsync(
          () => precacheImage(AssetImage('assets/saathi/$src.png'), context),
        );
      }
      for (final width in [320, 635, 1280, 390]) {
        tester.view.physicalSize = Size(
          width.toDouble(),
          width == 1280 ? 1080 : 844,
        );
        await tester.pumpAndSettle();
        expect(find.text('₹3,800'), findsOneWidget);
        expect(tester.takeException(), isNull, reason: 'home $width');
        await capture('home-$width');
      }
      await tester.tap(find.byTooltip('Hide amounts'));
      await tester.pumpAndSettle();
      expect(find.text('₹3,800'), findsNothing);
      await tester.tap(find.text('Plan my EMI'));
      await tester.pumpAndSettle();
      expect(find.text('Show amounts to edit?'), findsOneWidget);
      await tester.tap(find.text('Cancel'));
      await tester.pumpAndSettle();
      expect(find.text('₹3,800'), findsNothing);
      await tester.tap(find.byTooltip('Show amounts'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('See the maths'));
      await tester.pumpAndSettle();
      expect(find.text('After EMI'), findsOneWidget);
      await capture('estimate');
      Navigator.pop(tester.element(find.text('After EMI')));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Rest'));
      await tester.pumpAndSettle();
      expect(find.text('₹4,550'), findsOneWidget);
      await tester.ensureVisible(find.byTooltip('Undo'));
      await tester.pumpAndSettle();
      await tester.tap(find.byTooltip('Undo'));
      await tester.pumpAndSettle();
      expect(find.text('₹3,800'), findsOneWidget);
      await tester.ensureVisible(find.byTooltip('Daily ledger'));
      await tester.pumpAndSettle();
      await tester.tap(find.byTooltip('Daily ledger'));
      await tester.pumpAndSettle();
      expect(find.text('Earnings − expenses'), findsOneWidget);
      await capture('ledger');
      Navigator.pop(tester.element(find.text('Earnings − expenses')));
      await tester.pumpAndSettle();
      final router = container.read(routerProvider);
      for (final path in [
        '/suraksha',
        '/settings',
        '/profile',
        '/history',
        '/loan',
        '/insurance',
        '/speak',
        '/suraksha/checker',
        '/suraksha/complaint',
        '/tickets',
        '/emergency',
        '/cases',
        '/loan/example',
        '/insurance/claims/example',
        '/insurance/sessions/example',
        '/tickets/example',
        '/cases/example',
      ]) {
        router.go(path);
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 500));
        await tester.pump(const Duration(milliseconds: 500));
        expect(find.byType(SafarTitle), findsOneWidget, reason: path);
        expect(tester.takeException(), isNull, reason: path);
        if (path == '/history' || path == '/suraksha/complaint') {
          final labels = find.descendant(
            of: find.byType(ChoiceChip),
            matching: find.byType(RichText),
          );
          expect(labels, findsWidgets);
          for (final rich in tester.widgetList<RichText>(labels)) {
            expect(rich.text.style?.fontFamily, 'DM Sans');
          }
        }
        await capture(path.substring(1).replaceAll('/', '-'));
      }
      router.go('/home');
      container.read(nightMode.notifier).state = true;
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      await capture('home-night');
    },
  );
}
