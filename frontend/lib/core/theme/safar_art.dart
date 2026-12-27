import 'package:flutter/material.dart';

/// Keeps back, refresh, help, and route actions in the native AppBar.
class SafarTitle extends StatelessWidget {
  const SafarTitle(this.index, this.title, {super.key});
  final int index;
  final String title;
  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      return Row(
        children: [
          if (box.maxWidth >= 206) ...[
            SafarSpot(index, 48),
            const SizedBox(width: 12),
          ],
          Expanded(
            child: Tooltip(
              message: title,
              excludeFromSemantics: true,
              child: Text(
                title.replaceAll('\n', ' '),
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: Theme.of(context).textTheme.titleLarge?.copyWith(
                  fontSize: box.maxWidth < 206 ? 17 : 21,
                  height: 1.17,
                ),
              ),
            ),
          ),
        ],
      );
    },
  );
}

/// The three by three print sheet shares one decoded image across routes.
class SafarSpot extends StatelessWidget {
  const SafarSpot(this.index, this.size, {super.key});
  final int index;
  final double size;
  @override
  Widget build(BuildContext context) => SizedBox.square(
    dimension: size,
    child: ClipRRect(
      borderRadius: BorderRadius.circular(size * .43),
      child: OverflowBox(
        minWidth: size * 3,
        maxWidth: size * 3,
        minHeight: size * 3,
        maxHeight: size * 3,
        alignment: Alignment(
          (index % 3 - 1).toDouble(),
          (index ~/ 3 - 1).toDouble(),
        ),
        child: ColorFiltered(
          // Remove the white print stock while preserving saturated inks.
          colorFilter: const ColorFilter.matrix([
            1,
            0,
            0,
            0,
            0,
            0,
            1,
            0,
            0,
            0,
            0,
            0,
            1,
            0,
            0,
            -3,
            -3,
            -3,
            9,
            0,
          ]),
          child: Image.asset(
            'assets/saathi/spots.png',
            fit: BoxFit.fill,
            excludeFromSemantics: true,
          ),
        ),
      ),
    ),
  );
}

class SafarLogo extends StatelessWidget {
  const SafarLogo(this.width, {this.symbol = false, super.key});
  final double width;
  final bool symbol;
  @override
  Widget build(BuildContext context) => Semantics(
    label: 'Saathi',
    image: true,
    child: CustomPaint(
      size: Size(width, symbol ? width * 60 / 76 : width / 4),
      painter: _LogoPainter(Theme.of(context).colorScheme.onSurface, symbol),
    ),
  );
}

/// Paths from the approved Saathi lockup, in scooter and lettering coordinates.
class _LogoPainter extends CustomPainter {
  const _LogoPainter(this.ink, this.symbol);
  final Color ink;
  final bool symbol;
  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = ink
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round
      ..strokeWidth = 5.8;
    final red = ink.computeLuminance() > .5
        ? const Color(0xffff8055)
        : const Color(0xffd43b15);
    canvas.save();
    canvas.scale(size.width / (symbol ? 76 : 400));
    canvas.save();
    if (!symbol) {
      canvas.translate(0, .263);
      canvas.scale(1.657895);
    }
    for (final x in [18.0, 62.0]) {
      canvas.drawCircle(Offset(x, 45), 9.4, paint);
    }
    canvas.drawPath(
      Path()
        ..moveTo(16, 20)
        ..lineTo(31, 20)
        ..moveTo(43, 9)
        ..lineTo(52, 9)
        ..lineTo(55, 18),
      paint,
    );
    canvas.drawPath(
      Path()
        ..moveTo(5, 39)
        ..cubicTo(5, 30, 12, 24, 22, 24)
        ..lineTo(32, 24)
        ..quadraticBezierTo(36, 24, 36, 28)
        ..lineTo(35, 33)
        ..quadraticBezierTo(35, 37, 40, 37)
        ..lineTo(43, 37)
        ..cubicTo(50, 37, 52, 27, 48, 16)
        ..lineTo(47, 12)
        ..lineTo(57, 11)
        ..cubicTo(59, 18, 61, 24, 60, 30)
        ..quadraticBezierTo(70, 31, 74, 39)
        ..lineTo(56, 39)
        ..cubicTo(53, 44, 48, 46, 41, 46)
        ..lineTo(29, 46)
        ..cubicTo(28, 38, 22, 34, 14, 35)
        ..lineTo(8, 41)
        ..quadraticBezierTo(5, 42, 5, 39)
        ..close(),
      Paint()..color = red,
    );
    canvas.drawPath(
      Path()
        ..moveTo(47, 6)
        ..quadraticBezierTo(51, 2, 60, 2)
        ..cubicTo(64, 2, 65, 16, 60, 16)
        ..lineTo(49, 16)
        ..quadraticBezierTo(45, 16, 45, 11)
        ..close(),
      Paint()..color = ink,
    );
    canvas.drawOval(
      const Rect.fromLTWH(56, 5, 5, 8),
      Paint()..color = const Color(0xffffba25),
    );
    canvas.drawPath(
      Path()
        ..moveTo(3, 28)
        ..lineTo(23, 28)
        ..moveTo(4, 33)
        ..lineTo(14, 33),
      paint
        ..color = red
        ..strokeWidth = 3,
    );
    canvas.drawLine(
      const Offset(12, 28),
      const Offset(27, 28),
      paint
        ..color = const Color(0xfffff3d3)
        ..strokeWidth = 2.4,
    );
    canvas.restore();
    if (!symbol) {
      canvas.translate(138, 1.343);
      canvas.scale(1.87142857);
      canvas.translate(-38, -1);
      canvas.skew(-.105104, 0);
      paint
        ..color = ink
        ..strokeWidth = 6.3;
      canvas.drawPath(
        Path()
          ..moveTo(67, 23)
          ..cubicTo(62, 19, 53, 20, 53, 25)
          ..cubicTo(53, 31, 67, 28, 67, 35)
          ..cubicTo(67, 42, 54, 42, 51, 38),
        paint,
      );
      for (final x in [0.0, 25.0]) {
        canvas.drawPath(
          (Path()
                ..moveTo(92, 22)
                ..lineTo(92, 40)
                ..moveTo(92, 30.7)
                ..cubicTo(92, 17, 74.5, 18, 74.5, 31)
                ..cubicTo(74.5, 44, 92, 44, 92, 30.7))
              .shift(Offset(x, 0)),
          paint,
        );
      }
      canvas.drawPath(
        Path()
          ..moveTo(130, 13)
          ..lineTo(130, 35)
          ..quadraticBezierTo(130, 44, 140, 39)
          ..moveTo(124, 21)
          ..lineTo(139, 21)
          ..moveTo(147, 11)
          ..lineTo(147, 40)
          ..moveTo(147, 32)
          ..cubicTo(147, 18, 164, 17, 164, 28)
          ..lineTo(164, 40)
          ..moveTo(174, 22)
          ..lineTo(174, 40),
        paint,
      );
      canvas.drawCircle(const Offset(174, 12), 4.2, Paint()..color = red);
    }
    canvas.restore();
  }

  @override
  bool shouldRepaint(_LogoPainter old) =>
      old.ink != ink || old.symbol != symbol;
}
