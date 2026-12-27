// Run explicitly with flutter test --no-pub tool/export_safar_icons.dart.
// Renders the same vector as the dashboard. No external drawing tools required.
import 'dart:io';
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:saathi/core/theme/safar_art.dart';
import 'package:saathi/core/theme/safar_theme.dart';

// Apple requires an opaque RGB PNG, even when all alpha samples are 255.
Uint8List rgbPng(int size, Uint8List rgba) {
  final bytes = BytesBuilder()..add([137, 80, 78, 71, 13, 10, 26, 10]);
  Uint8List word(int value) =>
      (ByteData(4)..setUint32(0, value)).buffer.asUint8List();
  void chunk(String name, List<int> data) {
    bytes
      ..add(word(data.length))
      ..add(name.codeUnits)
      ..add(data);
    int crc = 0xffffffff;
    for (final b in name.codeUnits.followedBy(data)) {
      crc ^= b;
      for (int bit = 0; bit < 8; bit++) {
        crc = (crc >> 1) ^ ((crc & 1) == 1 ? 0xedb88320 : 0);
      }
    }
    bytes.add(word(crc ^ 0xffffffff));
  }

  chunk('IHDR', [...word(size), ...word(size), 8, 2, 0, 0, 0]);
  final pixels = Uint8List(size * (1 + size * 3));
  int offset = 0;
  for (int y = 0; y < size; y++) {
    offset++;
    for (int x = 0; x < size; x++) {
      final i = (y * size + x) * 4;
      if (rgba[i + 3] != 255) throw StateError('Transparent app icon');
      pixels[offset++] = rgba[i];
      pixels[offset++] = rgba[i + 1];
      pixels[offset++] = rgba[i + 2];
    }
  }
  chunk('IDAT', zlib.encode(pixels));
  chunk('IEND', []);
  return bytes.takeBytes();
}

void main() {
  testWidgets('Export native and web icon sizes from the Saathi vector', (
    tester,
  ) async {
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(1024, 1024);
    addTearDown(tester.view.reset);
    final key = GlobalKey();
    await tester.pumpWidget(
      Theme(
        data: saathiTheme(false),
        child: RepaintBoundary(
          key: key,
          child: const ColoredBox(
            color: Color(0xfffcf7e9),
            child: Directionality(
              textDirection: TextDirection.ltr,
              child: Center(child: SafarLogo(708, symbol: true)),
            ),
          ),
        ),
      ),
    );
    final boundary =
        key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
    await tester.runAsync(() async {
      final images = <int, Uint8List>{};
      Future<void> write(String path, int n) async {
        if (!images.containsKey(n)) {
          final image = await boundary.toImage(pixelRatio: n / 1024);
          final raw = await image.toByteData(
            format: ui.ImageByteFormat.rawRgba,
          );
          images[n] = rgbPng(n, raw!.buffer.asUint8List());
          image.dispose();
        }
        final target = File(path);
        if (!target.existsSync()) throw StateError(path);
        await target.writeAsBytes(images[n]!);
      }

      await write('web/favicon.png', 48);
      for (final n in [192, 512]) {
        await write('web/icons/Icon-$n.png', n);
        await write('web/icons/Icon-maskable-$n.png', n);
      }
      for (final e in {
        'mdpi': 48,
        'hdpi': 72,
        'xhdpi': 96,
        'xxhdpi': 144,
        'xxxhdpi': 192,
      }.entries) {
        await write(
          'android/app/src/main/res/mipmap-${e.key}/ic_launcher.png',
          e.value,
        );
      }
      for (final file in Directory(
        'ios/Runner/Assets.xcassets/AppIcon.appiconset',
      ).listSync()) {
        final m = RegExp(r'Icon-App-([0-9.]+)x[0-9.]+@([123])x\.png$')
            .firstMatch(file.path);
        if (m != null)
          await write(
            file.path,
            (double.parse(m[1]!) * int.parse(m[2]!)).round(),
          );
      }
    });
  });
}
