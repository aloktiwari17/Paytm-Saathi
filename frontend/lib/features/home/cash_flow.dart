import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../../app/dashboard_shell.dart';
import '../../core/theme/app_typography.dart';

final rupees = NumberFormat.currency(
  locale: 'en_IN',
  symbol: '₹',
  decimalDigits: 0,
);
String money(num n) => rupees.format(n);
String moneyFor(Locale locale, num n) => locale.displayDigits(money(n));
num total(List<num> list, int n) =>
    list.reversed.take(n).fold<num>(0, (a, b) => a + b);
const accent = Color(0xFF12695F), orange = Color(0xFFD74318);

class CashFlow extends StatefulWidget {
  const CashFlow(
    this.t,
    this.hidden,
    this.toggle, {
    super.key,
    required this.earnings,
    required this.expenses,
    required this.asOf,
  });
  final List<num> earnings, expenses;
  final DateTime asOf;
  final Copy t;
  final bool hidden;
  final VoidCallback toggle;
  @override
  State<CashFlow> createState() => _Cash();
}

class _Cash extends State<CashFlow> {
  int? period, selected;
  @override
  void didUpdateWidget(CashFlow old) {
    super.didUpdateWidget(old);
    if (widget.hidden ||
        old.asOf != widget.asOf ||
        old.earnings != widget.earnings)
      selected = null;
  }

  @override
  Widget build(BuildContext context) {
    final script = Localizations.localeOf(context);
    final c = Theme.of(context).colorScheme;
    final small = MediaQuery.sizeOf(context).width < 740;
    final dark = c.brightness == Brightness.dark;
    final incomeColor = dark ? const Color(0xff8be1cc) : accent;
    final costColor = dark ? const Color(0xffff9b72) : orange;
    final earnings = widget.earnings, expenses = widget.expenses;
    final windows = [7, 14, 30].where((d) => d <= earnings.length).toList();
    final n = windows.contains(period) ? period! : (small ? 7 : windows.last);
    final ceiling =
        400 *
        math.max(
          1,
          ([
                    ...earnings.reversed.take(n),
                    ...expenses.reversed.take(n),
                  ].reduce((a, b) => a > b ? a : b) /
                  400)
              .ceil(),
        );
    final t = widget.t;
    final locale = script.languageCode;
    final i = selected != null && selected! < n ? selected : null;
    String day(int index) => script.displayDigits(
      DateFormat(
        n == 7 ? 'EEE' : 'd MMM',
        locale,
      ).format(widget.asOf.subtract(Duration(days: n - index))),
    );
    final dim = TextStyle(
      fontSize: script.usesYatra
          ? 13
          : small
          ? 11
          : 12,
      color: c.onSurfaceVariant,
    );
    Widget metric(String label, List<num> list, Color color) => Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            CircleAvatar(backgroundColor: color, radius: 4),
            const SizedBox(width: 7),
            Text(label, style: dim.copyWith(fontSize: 14)),
          ],
        ),
        if (widget.hidden)
          const Text('••••', style: TextStyle(fontSize: 26))
        else
          TweenAnimationBuilder<double>(
            tween: Tween(end: total(list, n).toDouble()),
            duration: MediaQuery.disableAnimationsOf(context)
                ? Duration.zero
                : const Duration(milliseconds: 240),
            builder: (_, v, child) => Text(
              moneyFor(script, v),
              style: TextStyle(
                fontSize: small ? 24 : 29,
                fontWeight: script.weight(FontWeight.w700),
                letterSpacing: script.tracking(-1),
              ),
            ),
          ),
      ],
    );
    return Card(
      margin: EdgeInsets.zero,
      child: Padding(
        padding: EdgeInsets.all(small ? 16 : 26),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    t('Cash flow|पैसों का हिसाब|पैशांचा हिशेब|Paise ka hisaab'),
                    style: TextStyle(
                      fontSize: small ? 18 : 21,
                      fontWeight: script.weight(FontWeight.w700),
                    ),
                  ),
                ),
                IconButton(
                  tooltip: t(
                    'Show or hide amounts|रकम दिखाएँ या छिपाएँ|रक्कम दाखवा किंवा लपवा|Rakam dikhao ya chhupao',
                  ),
                  onPressed: () {
                    setState(() => selected = null);
                    widget.toggle();
                  },
                  icon: Icon(
                    widget.hidden
                        ? Icons.visibility_off_outlined
                        : Icons.visibility_outlined,
                    size: 18,
                  ),
                ),
              ],
            ),
            Wrap(
              crossAxisAlignment: WrapCrossAlignment.center,
              spacing: 4,
              children: [
                Text(t('Days|दिन|दिवस|Din'), style: dim.copyWith(fontSize: 14)),
                for (final d in windows)
                  Semantics(
                    selected: d == n,
                    child: Tooltip(
                      message: t(
                        'Last # days|पिछले # दिन|मागील # दिवस|Pichhle # din',
                      ).replaceAll('#', script.displayDigits(d.toString())),
                      child: TextButton(
                        style: TextButton.styleFrom(
                          backgroundColor: n == d ? c.onSurface : null,
                          foregroundColor: n == d
                              ? c.surface
                              : c.onSurfaceVariant,
                          shape: const CircleBorder(),
                          padding: EdgeInsets.zero,
                        ),
                        onPressed: () => setState(() {
                          period = d;
                          selected = null;
                        }),
                        child: Text(script.displayDigits(d.toString())),
                      ),
                    ),
                  ),
                if (!widget.hidden)
                  IconButton(
                    tooltip: t(
                      'Daily ledger|रोज़ का हिसाब|रोजचा हिशेब|Roz ka hisaab',
                    ),
                    icon: const Icon(Icons.list_alt_outlined),
                    onPressed: () {
                      showModalBottomSheet<void>(
                        context: context,
                        useRootNavigator: true,
                        showDragHandle: true,
                        useSafeArea: true,
                        builder: (ctx) => SafeArea(
                          child: ListView(
                            padding: const EdgeInsets.fromLTRB(20, 0, 20, 18),
                            children: [
                              Text(
                                t(
                                  'Daily ledger|रोज़ का हिसाब|रोजचा हिशेब|Roz ka hisaab',
                                ),
                                style: Theme.of(context).textTheme.titleLarge,
                              ),
                              Text(
                                t(
                                  'Earnings − expenses|कमाई − खर्च|कमाई − खर्च|Kamaai − kharcha',
                                ),
                              ),
                              for (int k = n - 1; k >= 0; k--)
                                ListTile(
                                  contentPadding: EdgeInsets.zero,
                                  title: Text(
                                    script.displayDigits(
                                      DateFormat.MMMEd(locale).format(
                                        widget.asOf.subtract(
                                          Duration(days: n - k),
                                        ),
                                      ),
                                    ),
                                  ),
                                  subtitle: Text(
                                    '${moneyFor(script, earnings[earnings.length - n + k])} − ${moneyFor(script, expenses[expenses.length - n + k])}',
                                  ),
                                  trailing: Text(
                                    moneyFor(
                                      script,
                                      earnings[earnings.length - n + k] -
                                          expenses[expenses.length - n + k],
                                    ),
                                    style: Theme.of(context)
                                        .textTheme
                                        .titleMedium,
                                  ),
                                ),
                            ],
                          ),
                        ),
                      );
                    },
                  ),
              ],
            ),
            const SizedBox(height: 10),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Flexible(
                  child: FittedBox(
                    child: metric(
                      t('Earnings|कमाई|कमाई|Kamaai'),
                      earnings,
                      incomeColor,
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                Flexible(
                  child: FittedBox(
                    child: metric(
                      t('Expenses|खर्च|खर्च|Kharcha'),
                      expenses,
                      costColor,
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                Flexible(
                  child: FittedBox(
                    child: metric(
                      t("Net|शेष|शिल्लक|Bachat"),
                      List<num>.generate(
                        earnings.length,
                        (k) => earnings[k] - expenses[k],
                      ),
                      c.onSurface,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),
            Expanded(
              child: widget.hidden
                  ? Center(
                      child: Icon(
                        Icons.visibility_off_outlined,
                        color: c.outlineVariant,
                      ),
                    )
                  : LayoutBuilder(
                      builder: (_, box) {
                        final scale =
                            MediaQuery.textScalerOf(context).scale(12) / 12;
                        final left =
                            (moneyFor(script, ceiling).length * 7.3 * scale +
                                    10)
                                .clamp(42.0, box.maxWidth.clamp(126, 400) / 3);
                        final right = math.min(30.0, 18 * scale);
                        final h = box.maxHeight - 16 - 15 * scale,
                            w = box.maxWidth - left - right;
                        if (h < 20 || w < 60) return const SizedBox.shrink();
                        void point(double dx) {
                          final k = (dx / w * n)
                              .floor()
                              .clamp(0, n - 1)
                              .toInt();
                          if (selected != k) setState(() => selected = k);
                        }

                        final ticks = (w / ((n == 7 ? 36 : 55) * scale))
                            .floor()
                            .clamp(1, 6);
                        final levels = h > 96 * scale ? 4 : 2;
                        return Stack(
                          clipBehavior: Clip.none,
                          children: [
                            for (int j = 0; j <= levels; j++)
                              Positioned(
                                left: 0,
                                width: left - 7,
                                top: h * j / levels + 8,
                                child: FractionalTranslation(
                                  translation: const Offset(0, -.5),
                                  child: FittedBox(
                                    fit: BoxFit.scaleDown,
                                    alignment: Alignment.centerRight,
                                    child: Text(
                                      moneyFor(
                                        script,
                                        ceiling * (1 - j / levels),
                                      ),
                                      style: dim,
                                    ),
                                  ),
                                ),
                              ),
                            for (int j = 0; j <= ticks; j++)
                              Positioned(
                                top: h + 14,
                                left:
                                    left +
                                    w *
                                        ((j * (n - 1) / ticks).round() + .5) /
                                        n,
                                child: FractionalTranslation(
                                  translation: const Offset(-.5, 0),
                                  child: Text(
                                    day((j * (n - 1) / ticks).round()),
                                    style: dim,
                                  ),
                                ),
                              ),
                            Positioned(
                              left: left,
                              top: 8,
                              width: w,
                              height: h,
                              child: MouseRegion(
                                onHover: (e) => point(e.localPosition.dx),
                                onExit: (_) => setState(() => selected = null),
                                child: GestureDetector(
                                  behavior: HitTestBehavior.opaque,
                                  onTapDown: (e) => point(e.localPosition.dx),
                                  onHorizontalDragUpdate: (e) =>
                                      point(e.localPosition.dx),
                                  child: CustomPaint(
                                    painter: _Plot(
                                      n,
                                      c.outlineVariant,
                                      i,
                                      earnings,
                                      expenses,
                                      ceiling,
                                      incomeColor,
                                      costColor,
                                    ),
                                  ),
                                ),
                              ),
                            ),
                            if (i != null)
                              Positioned(
                                width: math.min(box.maxWidth, 176 * scale),
                                left: (left + w * (i + .5) / n - 88 * scale)
                                    .clamp(
                                      0,
                                      math.max(0, box.maxWidth - 176 * scale),
                                    )
                                    .toDouble(),
                                top: -8,
                                child: IgnorePointer(
                                  child: Container(
                                    padding: const EdgeInsets.all(8),
                                    decoration: BoxDecoration(
                                      color: c.onSurface,
                                      borderRadius: BorderRadius.circular(10),
                                    ),
                                    child: Text(
                                      '${day(i)}   +${moneyFor(script, earnings[earnings.length - n + i])}   −${moneyFor(script, expenses[expenses.length - n + i])}',
                                      textAlign: TextAlign.center,
                                      style: TextStyle(
                                        fontSize: 12,
                                        color: c.surface,
                                      ),
                                    ),
                                  ),
                                ),
                              ),
                          ],
                        );
                      },
                    ),
            ),
          ],
        ),
      ),
    );
  }
}

class _Plot extends CustomPainter {
  final int n;
  final Color grid, incomeColor, costColor;
  final int? selected;
  final List<num> earnings, expenses;
  final num ceiling;
  _Plot(
    this.n,
    this.grid,
    this.selected,
    this.earnings,
    this.expenses,
    this.ceiling,
    this.incomeColor,
    this.costColor,
  );
  @override
  void paint(Canvas canvas, Size size) {
    final h = size.height, w = size.width;
    final pen = Paint()..color = grid;
    for (int i = 0; i < 5; i++) {
      for (double x = 0; x < w; x += 9) {
        canvas.drawLine(Offset(x, h * i / 4), Offset(x + 5, h * i / 4), pen);
      }
    }
    final dx = w / n;
    final bar = math.min(20.0, dx * .34);
    for (var k = 0; k < n; k++) {
      final x = dx * (k + .5);
      if (selected == k) {
        canvas.drawRRect(
          RRect.fromRectAndRadius(
            Rect.fromLTWH(k * dx, 0, dx, h),
            const Radius.circular(8),
          ),
          Paint()..color = const Color(0x33ffb328),
        );
      }
      for (final expense in [false, true]) {
        final data = expense ? expenses : earnings;
        final height = h * (data[data.length - n + k] / ceiling).clamp(0, 1);
        if (height <= 0) continue;
        final left = x + (expense ? dx * .035 : -bar - dx * .035);
        final rect = RRect.fromRectAndCorners(
          Rect.fromLTWH(left, h - height, bar, height),
          topLeft: const Radius.circular(4),
          topRight: const Radius.circular(4),
        );
        canvas.drawRRect(
          rect,
          Paint()..color = expense ? costColor : incomeColor,
        );
        if (expense) {
          canvas.save();
          canvas.clipRRect(rect);
          final hatch = Paint()
            ..color = costColor == orange
                ? const Color(0xffffb366)
                : const Color(0xffb73313)
            ..strokeWidth = 1.4;
          for (double y = h - height; y < h + bar; y += 5) {
            canvas.drawLine(
              Offset(left, y),
              Offset(left + bar, y - bar),
              hatch,
            );
          }
          canvas.restore();
        }
      }
    }
  }

  @override
  bool shouldRepaint(_Plot old) =>
      earnings != old.earnings ||
      expenses != old.expenses ||
      n != old.n ||
      ceiling != old.ceiling ||
      selected != old.selected ||
      grid != old.grid ||
      incomeColor != old.incomeColor ||
      costColor != old.costColor;
}
