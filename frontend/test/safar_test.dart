import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:saathi/app/dashboard_shell.dart';
import 'package:saathi/core/storage/local_prefs.dart';
import 'package:saathi/features/home/dashboard.dart';
import 'package:saathi/features/home/planner.dart';
import 'package:saathi/features/home/cash_flow.dart';

void main() {
  final day = DateTime(2026, 12, 25);
  final due = DateTime(2026, 12, 30);
  final earnings = List<num>.filled(30, 1000);
  final expenses = List<num>.filled(30, 250);
  for (final language in SaathiLanguage.values) {
    testWidgets('Safar components ${language.name} at compact and wide sizes', (
      tester,
    ) async {
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      final t = words(language);
      final locale = language.locale;
      for (final width in [320.0, 390.0, 635.0, 1280.0]) {
        tester.view.physicalSize = Size(width, 1000);
        Set<int> days = {0, 1, 3, 4};
        await tester.pumpWidget(
          MaterialApp(
            key: ValueKey(width),
            locale: locale,
            supportedLocales: [locale],
            localizationsDelegates: GlobalMaterialLocalizations.delegates,
            theme: saathiTheme(width == 390, locale: locale),
            home: Scaffold(
              appBar: AppBar(title: SafarTitle(4, t(titles[2]))),
              body: StatefulBuilder(
                builder: (context, set) => ListView(
                  children: [
                    const Align(child: SafarLogo(140)),
                    WorkdayStrip(
                      asOf: day,
                      due: due,
                      count: 5,
                      selected: days,
                      t: t,
                      onChanged: (v) => set(() => days = v),
                    ),
                    SizedBox(
                      height: 340,
                      child: CashFlow(
                        t,
                        false,
                        () {},
                        earnings: earnings,
                        expenses: expenses,
                        asOf: day,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);
        await tester.tap(find.text(t('Rest|छुट्टी|सुटी|Chhutti')));
        await tester.pumpAndSettle();
        expect(days.length, 5);
        expect(estimate([2000, days.length, 1000, 250, 1200]), 4550);
        expect(tester.takeException(), isNull);
      }
    });
  }
  testWidgets(
    'Exact input, slider, review and save keep original draft separate',
    (tester) async {
      final plan = [2000, 4, 1000, 250, 1200];
      List<int>? result;
      await tester.pumpWidget(
        MaterialApp(
          theme: saathiTheme(false),
          home: Scaffold(
            body: Builder(
              builder: (context) => FilledButton(
                onPressed: () async {
                  result = await showModalBottomSheet<List<int>>(
                    context: context,
                    isScrollControlled: true,
                    builder: (_) => Planner(
                      initial: plan,
                      asOf: day,
                      due: due,
                      earnings: earnings,
                      expenses: expenses,
                      emi: 4300,
                      t: words(SaathiLanguage.english),
                    ),
                  );
                },
                child: const Text('Open'),
              ),
            ),
          ),
        ),
      );
      await tester.tap(find.text('Open'));
      await tester.pumpAndSettle();
      expect(find.byType(Slider), findsWidgets);
      final edit = find.byTooltip('Set aside today');
      await tester.ensureVisible(edit);
      await tester.tap(edit);
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextFormField), '२०३७');
      await tester.tap(find.text('Apply'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Review'));
      await tester.pumpAndSettle();
      expect(result, isNull);
      await tester.tap(find.text('Save plan'));
      await tester.pumpAndSettle();
      expect(result, [2037, 4, 1000, 250, 1200]);
      expect(plan.first, 2000);
    },
  );
}
