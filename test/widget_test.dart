import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:paytm_saathi/main.dart';

void main() {
  testWidgets('renders the Saathi estimate and switches prototype styles', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(1280, 900);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(const MyApp());

    expect(find.text('Saathi'), findsOneWidget);
    expect(find.text('Shortfall'), findsWidgets);
    expect(find.text('₹500'), findsWidgets);

    await tester.tap(find.text('2 · Intelligent canvas'));
    await tester.pumpAndSettle();
    expect(find.text('YOUR QUESTIONS'), findsOneWidget);
    expect(find.text('Can I cover my EMI?'), findsOneWidget);

    await tester.tap(find.text('3 · Data art'));
    await tester.pumpAndSettle();
    expect(find.text('Where it goes'), findsOneWidget);
  });

  testWidgets('shows the claim draft dialog and advances its demo steps', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(1280, 900);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(const MyApp());
    await tester.tap(find.text('Add details').first);
    await tester.pumpAndSettle();
    expect(find.text('Where did it happen?'), findsOneWidget);

    await tester.tap(find.text('Pune'));
    await tester.pumpAndSettle();
    expect(find.text('Was anything damaged?'), findsOneWidget);
  });
}
