import 'package:flutter/material.dart';

import '../../app/dashboard_shell.dart';
import '../../core/theme/app_typography.dart';
import 'cash_flow.dart';

import 'package:intl/intl.dart';

import '../../shared/widgets/safar_controls.dart';

int estimate(List<int> p) => p[0] + p[1] * (p[2] - p[3]) - p[4];

class Planner extends StatefulWidget {
  const Planner({
    super.key,
    required this.initial,
    required this.asOf,
    required this.earnings,
    required this.expenses,
    required this.emi,
    required this.due,
    required this.t,
  });
  final List<int> initial;
  final num emi;
  final DateTime due, asOf;
  final List<num> earnings, expenses;
  final Copy t;
  @override
  State<Planner> createState() => _Planner();
}

class _Planner extends State<Planner> {
  late final p = [...widget.initial];
  bool review = false;
  final scroll = ScrollController();
  @override
  void dispose() {
    scroll.dispose();
    super.dispose();
  }

  void setReview(bool value) {
    if (scroll.hasClients) scroll.jumpTo(0);
    setState(() => review = value);
  }

  Future<void> editValue(int index, String label, int limit) async {
    final script = Localizations.localeOf(context);
    final t = widget.t;
    final form = GlobalKey<FormState>();
    int? parsed;
    final result = await showDialog<int>(
      context: context,
      builder: (ctx) {
        void submit() {
          if (form.currentState!.validate()) Navigator.pop(ctx, parsed);
        }

        return AlertDialog(
          scrollable: true,
          title: Text(label),
          content: Form(
            key: form,
            child: TextFormField(
              autofocus: true,
              initialValue: script.displayDigits(p[index].toString()),
              keyboardType: TextInputType.number,
              decoration: InputDecoration(
                prefixText: index == 1 ? null : '₹ ',
                helperText: script.displayDigits('0 – $limit'),
              ),
              validator: (value) {
                final raw = (value ?? '').trim().replaceAllMapped(
                  RegExp('[०-९]'),
                  (m) => (m[0]!.codeUnitAt(0) - 0x966).toString(),
                );
                parsed = RegExp(r'^[0-9]+$').hasMatch(raw)
                    ? int.tryParse(raw)
                    : null;
                return parsed == null || parsed! > limit
                    ? script.displayDigits('0 – $limit')
                    : null;
              },
              onFieldSubmitted: (_) => submit(),
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx),
              child: Text(t('Cancel|रद्द करें|रद्द करा|Cancel')),
            ),
            FilledButton(
              onPressed: submit,
              child: Text(t('Apply|लागू करें|लागू करा|Lagao')),
            ),
          ],
        );
      },
    );
    if (mounted && result != null) setState(() => p[index] = result);
  }

  @override
  Widget build(BuildContext context) {
    final script = Localizations.localeOf(context);
    final t = widget.t;
    final earnings = widget.earnings, expenses = widget.expenses;
    final days = widget.due
        .difference(widget.asOf)
        .inDays
        .clamp(0, 365)
        .toInt();
    final remaining = estimate(p) - widget.emi;
    final fields = [
      ('Set aside today|आज बचाई रकम|आजची बचत|Aaj ki bachat', 10000),
      (
        'Workdays before EMI|किस्त तक काम के दिन|हप्त्यापूर्वी कामाचे दिवस|EMI se pehle kaam ke din',
        days,
      ),
      ('Daily earnings|रोज़ की कमाई|रोजची कमाई|Roz ki kamaai', 3000),
      ('Daily work costs|रोज़ का खर्च|दिवसाचा खर्च|Roz ka kharcha', 3000),
      ('Other expenses|अन्य खर्च|इतर खर्च|Aur kharche', 10000),
    ];
    final c = Theme.of(context).colorScheme;
    final due = script.displayDigits(
      DateFormat.yMMMd(script.languageCode).format(widget.due),
    );
    String display(int i) =>
        i == 1 ? script.displayDigits(p[i].toString()) : moneyFor(script, p[i]);
    final compact =
        MediaQuery.sizeOf(context).height < 530 ||
        MediaQuery.textScalerOf(context).scale(16) > 21;
    final summary = Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: c.surfaceContainerHigh,
        borderRadius: BorderRadius.circular(18),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            '${t("EMI due|किस्त की तारीख|हप्त्याची तारीख|EMI due")} $due',
            style: Theme.of(context).textTheme.labelLarge,
          ),
          const SizedBox(height: 5),
          Text(
            '${moneyFor(script, estimate(p))} − ${moneyFor(script, widget.emi)}',
            style: TextStyle(color: c.onSurfaceVariant),
          ),
          const SizedBox(height: 3),
          Text(
            '${moneyFor(script, remaining.abs())} ${t(remaining >= 0 ? "left after EMI|किस्त के बाद बचेंगे|हप्त्यानंतर उरतील|EMI ke baad" : "short of EMI|कम पड़ेंगे|कमी पडतील|kam padenge")}',
            style: Theme.of(context).textTheme.titleLarge
                ?.copyWith(color: remaining < 0 ? c.error : c.primary),
          ),
        ],
      ),
    );
    return SafeArea(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(22, 0, 22, 16),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              t(
                review
                    ? 'Review plan|योजना जाँचें|योजना तपासा|Plan dekho'
                    : 'Plan my EMI|किस्त की योजना|हप्त्याचे नियोजन|EMI plan',
              ),
              style: Theme.of(context).textTheme.headlineSmall,
            ),
            const SizedBox(height: 12),
            if (!compact) summary,
            Flexible(
              child: ListView(
                controller: scroll,
                shrinkWrap: true,
                padding: const EdgeInsets.symmetric(vertical: 14),
                children: [
                  if (compact) ...[summary, const SizedBox(height: 12)],
                  if (review) ...[
                    SafarNotice(
                      t(
                        'Only the total workdays and amounts are saved. No payment will be made.|सिर्फ़ कुल दिन और रकम सहेजे जाएँगे। कोई भुगतान नहीं होगा।|फक्त एकूण दिवस व रक्कम जतन होईल. पैसे भरले जाणार नाहीत.|Sirf total din aur rakam save honge. Payment nahi hoga.',
                      ),
                      icon: Icons.shield_outlined,
                    ),
                    const SizedBox(height: 8),
                  ] else
                    SafarCaption(
                      t(
                        'Quick estimates|झटपट अनुमान|झटपट अंदाज|Quick estimates',
                      ),
                    ),
                  if (!review)
                    Wrap(
                      spacing: 8,
                      children: [
                        ActionChip(
                          label: Text(
                            t(
                              'Set expenses to ₹1,200|खर्च ₹१,२०० रखें|खर्च ₹१,२०० ठेवा|Kharcha ₹1,200 rakho',
                            ),
                          ),
                          onPressed: () => setState(() => p[4] = 1200),
                        ),
                        for (final n in [7, 30])
                          if (earnings.length >= n &&
                              total(earnings, n) <= 3000 * n &&
                              total(expenses, n) <= 3000 * n)
                            ActionChip(
                              label: Text(
                                t(
                                  '#-day average|# दिन का औसत|# दिवसांची सरासरी|# din ka average',
                                ).replaceAll(
                                  '#',
                                  script.displayDigits(n.toString()),
                                ),
                              ),
                              onPressed: () => setState(() {
                                p[2] = (total(earnings, n) / n).round();
                                p[3] = (total(expenses, n) / n).round();
                              }),
                            ),
                      ],
                    ),
                  for (int i = 0; i < fields.length; i++) ...[
                    if (review)
                      SafarFigure(t(fields[i].$1), display(i))
                    else ...[
                      Padding(
                        padding: const EdgeInsets.only(top: 4),
                        child: Row(
                          children: [
                            Expanded(
                              child: Text(
                                t(fields[i].$1),
                                style: Theme.of(context).textTheme.titleMedium,
                              ),
                            ),
                            const SizedBox(width: 6),
                            Flexible(
                              child: Align(
                                alignment: Alignment.centerRight,
                                child: Tooltip(
                                  message: t(fields[i].$1),
                                  child: TextButton.icon(
                                    style: TextButton.styleFrom(
                                      padding: const EdgeInsets.symmetric(
                                        horizontal: 7,
                                      ),
                                    ),
                                    onPressed: fields[i].$2 == 0
                                        ? null
                                        : () => editValue(
                                            i,
                                            t(fields[i].$1),
                                            fields[i].$2,
                                          ),
                                    iconAlignment: IconAlignment.end,
                                    label: Text(display(i)),
                                    icon: const Icon(
                                      Icons.edit_outlined,
                                      size: 17,
                                    ),
                                  ),
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                      if (fields[i].$2 > 0)
                        Semantics(
                          label: t(fields[i].$1),
                          child: Slider(
                            semanticFormatterCallback: (value) => i == 1
                                ? script.displayDigits(value.round().toString())
                                : moneyFor(script, value.round()),
                            min: 0,
                            max: fields[i].$2.toDouble(),
                            divisions: i == 1 ? days : fields[i].$2 ~/ 10,
                            value: p[i].clamp(0, fields[i].$2).toDouble(),
                            onChanged: (v) => setState(() => p[i] = v.round()),
                          ),
                        ),
                    ],
                  ],
                  const SizedBox(height: 12),
                  Text(
                    t(
                      'Estimate only. Include days off and bills in other expenses.|सिर्फ़ अनुमान। छुट्टी और बिल अन्य खर्च में जोड़ें।|फक्त अंदाज. सुट्टीचा खर्च व बिले इतर खर्चात जोडा.|Sirf estimate. Chhutti aur bills aur kharchon mein jodo.',
                    ),
                  ),
                ],
              ),
            ),
            Wrap(
              alignment: WrapAlignment.spaceBetween,
              crossAxisAlignment: WrapCrossAlignment.center,
              spacing: 5,
              runSpacing: 4,
              children: [
                TextButton(
                  onPressed: () =>
                      review ? setReview(false) : Navigator.pop(context),
                  child: Text(
                    t(
                      review
                          ? 'Edit|बदलें|बदला|Badlo'
                          : 'Cancel|रद्द करें|रद्द करा|Cancel',
                    ),
                  ),
                ),
                SafarAction(
                  t(
                    review
                        ? 'Save plan|योजना सहेजें|योजना जतन करा|Plan save karo'
                        : 'Review|जाँचें|तपासा|Review',
                  ),
                  p[1] > days
                      ? null
                      : () {
                          if (review) {
                            Navigator.pop(context, p);
                          } else {
                            setReview(true);
                          }
                        },
                  icon: review
                      ? Icons.check_rounded
                      : Icons.arrow_forward_rounded,
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
