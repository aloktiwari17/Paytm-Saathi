import 'package:saathi/core/theme/safar_art.dart';
import 'package:saathi/shared/case_coach.dart';
import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:uuid/uuid.dart';

import '../../core/storage/local_prefs.dart';
import '../../shared/speech_controls.dart';
import '../../shared/translations.dart';
import '../../shared/voice_api.dart';
import '../../shared/service_read.dart';
import '../../shared/widgets/safar_controls.dart';
import '../../app/dashboard_shell.dart' show art;

class LoanJourney extends ConsumerStatefulWidget {
  const LoanJourney({super.key, this.sessionId, this.initialText});
  final String? sessionId;
  final String? initialText;
  @override
  ConsumerState<LoanJourney> createState() => _LoanJourneyState();
}

class _LoanJourneyState extends ConsumerState<LoanJourney> {
  final text = TextEditingController();
  final cash = TextEditingController();
  final workdays = TextEditingController();
  final rate = TextEditingController();
  final spend = TextEditingController();
  final bills = TextEditingController();
  final inflow = TextEditingController();
  final restSpend = TextEditingController();
  bool balanceConfirmed = false, separateBills = false, historyUsed = false;
  String normalized(String value) {
    final digits = value.replaceAllMapped(
      RegExp('[०-९]'),
      (m) => (m[0]!.codeUnitAt(0) - 0x966).toString(),
    );
    return digits.trim().replaceFirst(
      RegExp(r'^(?:₹|Rs\.?)\s*', caseSensitive: false),
      '',
    );
  }

  int? amount(TextEditingController c) {
    final raw = normalized(c.text);
    if (raw.isEmpty) return null;
    if (!RegExp(r'^-?(?:\d+|\d{1,3}(?:,\d{2,3})*,\d{3})(?:\.\d{1,2})?$')
        .hasMatch(raw)) {
      throw const FormatException();
    }
    final parts = raw.replaceAll(RegExp('[-,]'), '').split('.');
    final value =
        int.parse(parts.first) * 100 +
        (parts.length == 1 ? 0 : int.parse(parts.last.padRight(2, '0')));
    return raw.startsWith('-') ? -value : value;
  }

  String rupees(dynamic paise) =>
      paise == null ? '' : (paise / 100).toStringAsFixed(2);
  void clearPlan() {
    for (final c in [cash, workdays, rate, spend, restSpend, bills, inflow]) {
      c.clear();
    }
    balanceConfirmed = false;
    separateBills = false;
    historyUsed = false;
  }

  Map<String, dynamic> planBody() {
    final days = normalized(workdays.text);
    if (!balanceConfirmed ||
        !separateBills ||
        amount(cash) == null ||
        days.isEmpty ||
        amount(inflow) == null ||
        amount(bills) == null)
      throw const FormatException();
    return {
      'current_balance_paise': amount(cash),
      'balance_confirmed': balanceConfirmed,
      'planned_workdays': int.parse(days),
      'income_per_workday_paise': amount(rate),
      'workday_expenses_paise': amount(spend),
      'nonworkday_expenses_paise': amount(restSpend),
      'other_income_paise': amount(inflow),
      'other_obligations_paise': amount(bills),
      'excludes_target_emi': separateBills,
      'estimate_source': historyUsed
          ? (history?['source'] == 'synthetic_sample'
                ? 'synthetic_example'
                : 'history_assisted')
          : 'rider_estimate',
    };
  }

  void restore(Map s) {
    clearPlan();
    final p = s['plan'];
    if (p == null) return;
    cash.text = rupees(p['current_balance_paise']);
    workdays.text = p['planned_workdays'].toString();
    rate.text = rupees(p['income_per_workday_paise']);
    spend.text = rupees(p['workday_expenses_paise']);
    restSpend.text = rupees(p['nonworkday_expenses_paise']);
    bills.text = rupees(p['other_obligations_paise']);
    inflow.text = rupees(p['other_income_paise']);
    history = s['context'];
    historyUsed = p['estimate_source'] != 'rider_estimate';
  }

  String get balanceLabel =>
      t('Liquid balance now', 'अभी उपलब्ध राशि', 'आत्ताची उपलब्ध शिल्लक');
  String get workCost => t(
    'Spending per workday',
    'काम वाले दिन का खर्च',
    'कामाच्या दिवसाचा खर्च',
  );
  String get restCost => t(
    'Spending per non-working day',
    'छुट्टी के दिन का खर्च',
    'सुट्टीच्या दिवसाचा खर्च',
  );
  List<Widget> planInputs(Map offer) => [
    Text(
      "${t('EMI due', 'किस्त की तारीख', 'हप्त्याची तारीख')}  ${offer['first_due_date']}",
    ),
    input(cash, '$balanceLabel (₹)'),
    CheckboxListTile(
      value: balanceConfirmed,
      onChanged: locked
          ? null
          : (v) => setState(() => balanceConfirmed = v == true),
      title: Text(
        t(
          'I confirm this amount is available now, before future income or bills.',
          'यह अभी की रकम है। भविष्य की कमाई या बिल शामिल नहीं हैं।',
          'ही आत्ताची रक्कम आहे. पुढील कमाई किंवा बिले यात धरलेली नाहीत.',
        ),
      ),
    ),
    Text(
      t(
        'Estimate remaining flows from now through the day before EMI (IST). Include only unpaid costs and income arriving before the debit. Enter 0 for none.',
        'अभी से किस्त से एक दिन पहले तक की बाकी आय और खर्च बताएँ। न हो तो 0 लिखें।',
        'आत्तापासून हप्त्याच्या आदल्या दिवसापर्यंत मिळणारी कमाई व बाकी खर्च द्या. नसल्यास 0 लिहा.',
      ),
    ),
    input(
      workdays,
      t(
        'Planned workdays before taking leave',
        'छुट्टी से पहले तय काम के दिन',
        'रजा घेण्यापूर्वी ठरलेले कामाचे दिवस',
      ),
    ),
    input(
      rate,
      t(
        'Estimated pay per workday (₹)',
        'काम के दिन की अनुमानित कमाई (₹)',
        'कामाच्या दिवसाची अंदाजित कमाई (₹)',
      ),
    ),
    if (history?['suggested_income_per_workday_paise'] != null)
      button(
        t(
          'Use estimated pay from demo history',
          'डेमो की अनुमानित कमाई लें',
          'डेमोचा कमाईचा अंदाज वापरा',
        ),
        () => setState(() {
          rate.text = rupees(history!['suggested_income_per_workday_paise']);
          historyUsed = true;
        }),
      ),
    input(spend, '$workCost (₹)'),
    input(restSpend, '$restCost (₹)'),
    input(
      inflow,
      t(
        'Other expected income (₹)',
        'अन्य अनुमानित आय (₹)',
        'इतर अपेक्षित उत्पन्न (₹)',
      ),
    ),
    input(
      bills,
      t(
        'Other outstanding bills before EMI (₹)',
        'किस्त से पहले अन्य देय बिल (₹)',
        'हप्त्यापूर्वी इतर देणी (₹)',
      ),
    ),
    CheckboxListTile(
      value: separateBills,
      onChanged: locked
          ? null
          : (v) => setState(() => separateBills = v == true),
      title: Text(
        t(
          'Other bills exclude this EMI and the daily costs above.',
          'अन्य बिल में यह किस्त और ऊपर के रोज़ के खर्च शामिल नहीं हैं।',
          'इतर देण्यांत हा हप्ता व वरील रोजचा खर्च समाविष्ट नाहीत.',
        ),
      ),
    ),
  ];

  List<Widget> planReview(Map s) {
    final p = s['plan'];
    if (p == null)
      return [
        Text(
          t(
            'Edit to confirm a new balance and schedule.',
            'राशि और काम के दिन फिर भरें।',
            'शिल्लक व वेळापत्रक पुन्हा द्या.',
          ),
        ),
      ];
    return [
      Text(
        "${t('Confirmed balance', 'पुष्ट राशि', 'निश्चित शिल्लक')}  ${money(p['current_balance_paise'])}",
      ),
      Text(
        "${p['balance_as_of'].toString().substring(0, 16).replaceFirst('T', ' ')} IST → ${p['due_date']}",
      ),
      Text(
        "${t('Calendar days / planned workdays', 'कुल दिन / तय काम के दिन', 'एकूण दिवस / कामाचे दिवस')}  ${p['calendar_days']} / ${p['planned_workdays']}",
      ),
      Text(
        "${t('Estimated pay per workday', 'अनुमानित दैनिक आय', 'अंदाजित दैनिक कमाई')}  ${money(p['income_per_workday_paise'])}",
      ),
      Text("$workCost  ${money(p['workday_expenses_paise'])}"),
      Text("$restCost  ${money(p['nonworkday_expenses_paise'])}"),
      Text(
        "${t('Other income / bills', 'अन्य आय / बिल', 'इतर कमाई / देणी')}  ${money(p['other_income_paise'])} / ${money(p['other_obligations_paise'])}",
      ),
    ];
  }

  final requests = <String, String>{};
  List offers = [];
  Map? doc, history;
  bool uncertain = false;
  Future<void> loadHistory({bool sample = false}) => run(() async {
    if (sample)
      await VoiceApi.call(
        '/me/context/sample?language=${ref.read(languageProvider).code}',
        body: {},
      );
    history = await VoiceApi.call("/loans/${doc!['id']}/context");
  });

  Widget snapshot(Map h) {
    final week = h['last7'], month = h['last30'];
    final lines = [
      h['source'] == 'synthetic_sample'
          ? t('Synthetic example', 'काल्पनिक उदाहरण', 'काल्पनिक उदाहरण')
          : t('Demo history', 'डेमो इतिहास', 'डेमो इतिहास'),
      "${h['as_of']} • IST",
      "${t('Daily income', 'रोज़ की आय', 'दैनिक उत्पन्न')} (7 / 30)  ${money(week['daily_income_paise'])} / ${money(month['daily_income_paise'])}",
      "${t('Daily change', 'दैनिक अंतर', 'दैनिक फरक')}  ${money(h['daily_change_paise'])}",
      "${t('30-day income', '30 दिन की कमाई', '30 दिवसांचे उत्पन्न')}  ${money(month['income_paise'])}",
      "${t('30-day expenses', '30 दिन का खर्च', '30 दिवसांचा खर्च')}  ${money(month['expenses_paise'])}",
      "${t('Average expenses per 30 days over 90 days', '90 दिनों में औसत 30 दिन का खर्च', '90 दिवसांत सरासरी 30 दिवसांचा खर्च')}  ${money(h['avg_30d_expenses_paise'])}",
      if (h['suggested_daily_expenses_paise'] != null) ...[
        "${t('Estimated pay per earning day', 'कमाई वाले दिन का अनुमान', 'कमाईच्या दिवसाचा अंदाज')}  ${money(h['suggested_income_per_workday_paise'])}",
        "${t('Estimated daily expenses', 'अनुमानित दैनिक खर्च', 'अंदाजित रोजचा खर्च')}  ${money(h['suggested_daily_expenses_paise'])}",
        t(
          'Uses lower pay per earning day and higher daily expenses over 7 and 30 days. Review your schedule and bills separately.',
          '7 और 30 दिनों में कम औसत कमाई और अधिक दैनिक खर्च। काम के दिन और बिल अलग जाँचें।',
          '7 व 30 दिवसांतील कमी सरासरी कमाई व जास्त दैनिक खर्च. कामाचे दिवस व देणी तपासा.',
        ),
      ],
    ].join('\n');
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          children: [
            SelectableText(lines),
            ListenButton(text: lines, enabled: !locked),
            if (h['source'] == 'unconfigured')
              button(
                t(
                  'Load fictional 90-day example',
                  '90 दिन का काल्पनिक उदाहरण लें',
                  '90 दिवसांचे काल्पनिक उदाहरण घ्या',
                ),
                () => loadHistory(sample: true),
              ),
          ],
        ),
      ),
    );
  }

  bool busy = false, voice = false, editing = false;
  TextEditingController? activeMic;
  bool get locked => busy || activeMic != null;
  String error = '';
  String t(String en, String hi, String mr) => tr(context, en, hi, mr);
  String get unknown => t('Not verified', 'पुष्टि नहीं हुई', 'पडताळलेले नाही');
  String money(dynamic value) =>
      value == null ? unknown : '₹${(value / 100).toStringAsFixed(2)}';
  @override
  void initState() {
    super.initState();
    text.text = widget.initialText ?? '';
    load(widget.sessionId);
  }

  @override
  void dispose() {
    text.dispose();
    cash.dispose();
    restSpend.dispose();
    for (final c in [workdays, rate, spend, bills, inflow]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> run(Future<void> Function() fn) async {
    if (busy) return;
    setState(() {
      busy = true;
      error = '';
    });
    try {
      await fn();
    } catch (e) {
      if (!mounted) return;
      if (e is FormatException) {
        error = t(
          'Enter current funds, planned days, other income and bills in digits. Use 0 if none.',
          'उपलब्ध रकम, काम के दिन, अन्य आय और बिल अंक में दें। न हो तो 0।',
          'शिल्लक, कामाचे दिवस, इतर उत्पन्न व देणी अंकांत द्या. नसल्यास 0.',
        );
        return;
      }
      if (e is DioException && e.response?.data is Map) {
        final reason = e.response?.data['detail'];
        if (reason == 'scenario' || reason == 'Clarify change in income') {
          error = t(
            'Describe only the additional change. Exclude the balance, EMI and bills already entered.',
            'सिर्फ नया बदलाव बताएं। रकम, किस्त और बिल दोबारा न जोड़ें।',
            'फक्त नवीन बदल सांगा. शिल्लक, हप्ता व देणी पुन्हा जोडू नका.',
          );
          return;
        }
        if (reason == 'workday_expenses_paise' ||
            reason == 'nonworkday_expenses_paise') {
          error = reason == 'workday_expenses_paise' ? workCost : restCost;
          return;
        }
        if (reason == 'income_per_workday_paise') {
          error = t(
            'Enter the pay per planned working day.',
            'हर काम के दिन की आय भरें।',
            'कामाच्या दिवसाची कमाई भरा.',
          );
          return;
        }
        if (reason == 'other_income_paise' ||
            reason == 'other_obligations_paise') {
          error = t(
            'Enter daily spending and other bills. Use 0 if none.',
            'रोज़ का खर्च और अन्य बिल भरें। नहीं तो 0 लिखें।',
            'रोजचा खर्च व इतर देणी भरा. नसल्यास 0 लिहा.',
          );
          return;
        }
        if (reason == 'affected_workdays' || reason == 'expense_period') {
          error = t(
            'Enter the change for this period in rupees.',
            'बदलाव रुपये में दें।',
            'बदल रुपयांत द्या.',
          );
          return;
        }
        if (reason == 'days_off' || reason == 'planned_workdays') {
          error = t(
            'Days off cannot exceed planned workdays. Check the EMI date.',
            'छुट्टी के दिन तय काम के दिनों से अधिक नहीं हो सकते। तारीख जाँचें।',
            'रजा कामाच्या दिवसांपेक्षा जास्त नसावी. तारीख तपासा.',
          );
          return;
        }
      }
      final code = e is DioException ? e.response?.statusCode : null;
      error =
          e is DioException &&
              e.response?.data is Map &&
              e.response?.data['detail'] == 'income_history_required'
          ? t(
              'Load 30 complete days of income or enter a rupee change.',
              '30 दिन की कमाई जोड़ें या रुपये में बदलाव बताएँ।',
              '30 दिवसांचे उत्पन्न जोडा किंवा रुपयांत बदल सांगा.',
            )
          : switch (code) {
              409 || 410 => t(
                'Refresh the session or select a current offer.',
                'सत्र अपडेट करें या नया प्रस्ताव चुनें।',
                'सत्र ताजे करा किंवा नवीन ऑफर निवडा.',
              ),
              422 => t(
                'Check the amount and details. Try one change at a time.',
                'राशि और जानकारी जाँचें। एक बार में एक बदलाव बताएं।',
                'रक्कम आणि तपशील तपासा. एका वेळी एक बदल सांगा.',
              ),
              _ => t(
                'Could not load. Refresh to retry.',
                'लोड नहीं हुआ। फिर कोशिश करें।',
                'लोड झाले नाही. पुन्हा प्रयत्न करा.',
              ),
            };
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> load(String? id) => run(() async {
    if (id == null) {
      offers = (await ref.read(serviceReadProvider)('/offers'))['items'];
      doc = null;
      history = null;
      clearPlan();
    } else {
      doc = await ref.read(serviceReadProvider)('/loans/$id');
      if (doc!['state'] == 'recall') {
        text.clear();
        clearPlan();
        history = null;
        voice = false;
      }
    }
  });
  Future<void> start(Map o) => run(() async {
    history = null;
    doc = await VoiceApi.call(
      '/loans',
      body: {
        'request_id': requests.putIfAbsent(
          o['source_id'],
          () => const Uuid().v4(),
        ),
        'language': ref.read(languageProvider).code,
        'offer_id': o['id'],
        'version': o['version'],
      },
    );
  });
  Future<void> act(String action) => run(() async {
    if (uncertain) {
      throw StateError('Review transcript');
    }
    final d = doc!;
    doc = await VoiceApi.call(
      '/loans/${d['id']}',
      body: {
        'action': action,
        'revision': d['revision'],
        'confirmed': ['answer', 'confirm', 'recall'].contains(action),
        if (['answer', 'scenario', 'recall'].contains(action))
          'text': text.text,
        if (action == 'scenario') ...{
          ...planBody(),
          'use_history': historyUsed,
          if (historyUsed && history != null)
            'profile_revision': history!['profile_revision'],
        },
        'uncertain': uncertain,
        'source': voice ? 'reviewed_voice' : 'typed',
      },
    );
    if (!mounted) return;
    if (['answer', 'teach_back', 'recall'].contains(action)) {
      text.clear();
      voice = false;
      history = null;
    }
    editing = false;
    uncertain = false;
  });
  Widget button(String title, VoidCallback fn) => Padding(
    padding: const EdgeInsets.only(top: 12),
    child: FilledButton(
      onPressed: locked || uncertain ? null : fn,
      child: Text(title, textAlign: TextAlign.center),
    ),
  );
  Widget terms(Map o) {
    final source = o['source_id'];
    final lines = [
      o['lender_name'],
      "${t('Principal', 'मूलधन', 'मुद्दल')}  ${money(o['principal_paise'])}",
      "APR  ${o['apr_pct'] == null ? unknown : "${o['apr_pct']}%"}",
      "${t('Processing fee', 'प्रोसेसिंग शुल्क', 'प्रक्रिया शुल्क')}  ${money(o['processing_fee_paise'])}",
      "${t('Late charge', 'विलंब शुल्क', 'विलंब शुल्क')}  ${money(o['late_fee_paise'])}",
      "${t('Cooling-off days', 'वापसी अवधि (दिन)', 'परतावा कालावधी (दिवस)')}  ${o['cooling_off_days'] ?? unknown}",
      "${t('Total repayment', 'कुल भुगतान', 'एकूण परतफेड')}  ${money(o['total_repayment_paise'])}",
      "${t('First payment', 'पहली किस्त', 'पहिला हप्ता')}  ${o['first_due_date'] ?? unknown}",
      for (final item in o['schedule'] ?? [])
        "${item['date']}    ${money(item['amount_paise'])}",
      "${t('Valid until', 'वैधता', 'वैधता')}  ${o['expires_at'].substring(0, 10)}",
    ].join('\n');
    return Card(
      child: ExpansionTile(
        leading: art('loan', 42),
        title: Text('$source'),
        subtitle: Text(
          t('View source disclosure', 'मूल विवरण देखें', 'मूळ तपशील पहा'),
        ),
        children: [
          Padding(
            padding: const EdgeInsets.all(16),
            child: SelectableText(lines, style: const TextStyle(height: 1.7)),
          ),
          ListenButton(text: lines),
        ],
      ),
    );
  }

  Widget input(TextEditingController c, String label) => Padding(
    padding: const EdgeInsets.only(top: 16),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(label),
        TextField(
          controller: c,
          enabled: !locked,
          onChanged: (_) => setState(() {
            uncertain = false;
            if (c == cash) balanceConfirmed = false;
            if (c == bills) separateBills = false;
          }),
          minLines: 1,
          maxLines: 4,
          decoration: const InputDecoration(border: OutlineInputBorder()),
        ),
        if (uncertain)
          TextButton(
            onPressed: locked ? null : () => setState(() => uncertain = false),
            child: Text(
              t(
                'I reviewed the transcript',
                'मैंने शब्द जाँचे हैं',
                'मी मजकूर तपासला आहे',
              ),
            ),
          ),
        VoiceInput(
          compact: true,
          key: ObjectKey(c),
          controller: c,
          onVoice: () {
            voice = true;
            if (c == cash) balanceConfirmed = false;
            if (c == bills) separateBills = false;
          },
          onUncertain: (v) => setState(() => uncertain = v),
          onActivity: (v) => setState(() => activeMic = v ? c : null),
          enabled: !locked,
        ),
      ],
    ),
  );
  List<Widget> journey(Map d) {
    if (d['state'] == 'recall')
      return [
        Text(
          t('One-week recall', 'एक हफ्ते बाद जाँच', 'एका आठवड्यानंतर तपासणी'),
        ),
        input(text, d['question']),
        ListenButton(text: d['question'], enabled: !locked),
        button(
          t(
            'Confirm recall answer',
            'उत्तर की पुष्टि करें',
            'उत्तराची पुष्टी करा',
          ),
          () => act('recall'),
        ),
      ];
    final Map offer = d['offer'];
    final state = d['state'];
    final Map? s = d['scenario'];
    final List assessments = d['assessments'];
    final canSimulate = offer['can_simulate'] == true;
    final assessing = ['assessed', 'teach_back'].contains(state);
    return [
      if (!assessing) ...[
        terms(offer),
        SelectableText(
          d['summary'],
          style: Theme.of(context).textTheme.titleMedium,
        ),
        ListenButton(text: d['summary']),
        CaseCoach(
          'loan',
          d['id'],
          d['revision'],
          enabled: !locked,
          income:
              canSimulate && ['explain', 'review', 'scenario'].contains(state),
        ),
      ],
      if (state == 'offer')
        button(
          t('Understand this offer', 'प्रस्ताव समझें', 'ऑफर समजून घ्या'),
          () => act('explain'),
        ),
      if (state == 'explain' && !canSimulate)
        button(
          t('Save summary', 'सारांश सहेजें', 'सारांश जतन करा'),
          () => act('finish'),
        ),
      if ((state == 'explain' && canSimulate) || editing) ...[
        button(
          t(
            'Compare my income and expenses',
            'मेरी कमाई और खर्च की तुलना करें',
            'माझे उत्पन्न व खर्च पाहा',
          ),
          () => loadHistory(),
        ),
        if (history != null) snapshot(history!),
        input(
          text,
          t(
            'What could change? For example, ₹1,200 less income.',
            'क्या बदल सकता है? जैसे ₹1,200 कम आय।',
            'काय बदलू शकते? उदा. ₹1,200 कमी उत्पन्न.',
          ),
        ),
        ...planInputs(offer),
        if (balanceConfirmed && separateBills)
          button(
            t('Review inputs', 'जानकारी जाँचें', 'तपशील तपासा'),
            () => act('scenario'),
          ),
      ],
      if (s != null && !editing && !assessing) ...[
        if (s['context'] != null) snapshot(s['context']),
        if (s['relation'] == 'alternatives')
          Text(t('Separate alternatives', 'अलग-अलग विकल्प', 'स्वतंत्र पर्याय')),
        ...planReview(s),
        for (final change in s['changes'])
          Text(
            "${change['direction'] == 'decrease' ? '−' : '+'} ${change['days_off'] != null
                ? "${change['days_off']} ${t('days off', 'दिन काम बंद', 'दिवस काम बंद')}"
                : change['percentage_change'] != null
                ? "${change['percentage_change']}% ${change['period']}"
                : money(change['delta_amount_paise'])}",
          ),
        if (s['plan'] != null && state == 'scenario')
          for (final result in [
            if (d['result'] != null) d['result'],
            ...?(d['alternatives'] as List?),
          ])
            Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      "${t('Estimated workdays / days off', 'अनुमानित काम / छुट्टी के दिन', 'अंदाजित कामाचे / सुट्टीचे दिवस')}  ${result['scenario_workdays']} / ${result['scenario_nonworkdays']}",
                    ),
                    Text(
                      "${t('Estimated income', 'अनुमानित आय', 'अंदाजित कमाई')}  +${money(result['estimated_income_paise'])}",
                    ),
                    Text(
                      "${t('Estimated spending', 'अनुमानित खर्च', 'अंदाजित खर्च')}  −${money(result['estimated_expenditure_paise'])}",
                    ),
                    Text(
                      "${t('Other bills', 'अन्य बिल', 'इतर देणी')}  −${money(result['other_obligations_paise'])}",
                    ),
                    if (result['scenario_workdays'] !=
                        result['planned_workdays'])
                      Text(
                        "${t('Missed earnings for comparison only', 'छूटी कमाई केवल तुलना के लिए', 'बुडालेली कमाई फक्त तुलनेसाठी')}  ${money(result['foregone_income_paise'])}",
                      ),
                    Text(
                      "${t('Projected before EMI', 'किस्त से पहले अनुमानित शेष', 'हप्त्यापूर्वी अंदाजित शिल्लक')}  ${money(result['projected_balance_paise'])}",
                    ),
                    Text(
                      "${t('EMI', 'किस्त', 'हप्ता')}  ${money(result['upcoming_emi_paise'])}",
                    ),
                    Text(
                      result['can_pay_emi']
                          ? "${t('Remaining', 'शेष', 'शिल्लक')}  ${money(result['surplus_paise'])}"
                          : "${t('Estimated gap', 'अनुमानित कमी', 'अंदाजित तूट')}  ${money(result['shortfall_paise'])}",
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                  ],
                ),
              ),
            ),
        if (state == 'review' && s['plan'] != null)
          button(
            t(
              'Confirm and calculate',
              'पुष्टि करके गणना करें',
              'पुष्टी करून गणना करा',
            ),
            () => act('confirm'),
          ),
        if (['scenario', 'review'].contains(state))
          TextButton(
            onPressed: locked
                ? null
                : () => setState(() {
                    editing = true;
                    restore(s);
                  }),
            child: Text(t('Edit scenario', 'बदलाव करें', 'तपशील बदला')),
          ),
      ],
      if (canSimulate &&
          d['requires_balance_review'] != true &&
          ['scenario', 'explain'].contains(state) &&
          !editing)
        button(
          t('Check my understanding', 'समझ जाँचें', 'समज तपासा'),
          () => act('teach_back'),
        ),
      if (assessing) ...[
        if (assessments.isNotEmpty)
          Text(switch (d['outcome']) {
            'understood' => t(
              'Both answers match',
              'दोनों उत्तर सही हैं',
              'दोन्ही उत्तरे बरोबर',
            ),
            'partial' => t(
              'One detail needs review',
              'एक जानकारी फिर देखें',
              'एक तपशील पुन्हा पहा',
            ),
            'uncertain' => t(
              'Please clarify the answer',
              'उत्तर स्पष्ट करें',
              'उत्तर स्पष्ट करा',
            ),
            _ => t(
              'Review the repayment details',
              'भुगतान की जानकारी जाँचें',
              'परतफेडीचे तपशील तपासा',
            ),
          }),
        if (assessments.isNotEmpty)
          for (final feedback in assessments.last['results'])
            Text(
              [
                feedback['feedback'],
                if (feedback['reexplain_hint'] != null)
                  feedback['reexplain_hint'],
              ].join(' '),
            ),
        input(text, d['question']),
        ListenButton(text: d['question']),
        button(
          assessments.isEmpty
              ? t(
                  'Confirm my answer',
                  'उत्तर की पुष्टि करें',
                  'उत्तराची पुष्टी करा',
                )
              : t('Confirm retry', 'फिर जवाब दें', 'पुन्हा उत्तर द्या'),
          () => act('answer'),
        ),
        if (state == 'assessed')
          button(
            t('Save summary', 'सारांश सहेजें', 'सारांश जतन करा'),
            () => act('finish'),
          ),
      ],
      if (state == 'summary' &&
          canSimulate &&
          d['recall_after'] != null &&
          !assessments.any((a) => a['kind'] == 'recall')) ...[
        Text(
          "${t('Review again on', 'फिर जाँचें', 'पुन्हा तपासा')} ${DateTime.parse(d['recall_after']).toLocal().toString().substring(0, 10)}",
        ),
        button(
          t('Refresh recall status', 'स्थिति देखें', 'स्थिती पहा'),
          () => load(d['id']),
        ),
      ],
      if (state == 'summary') ...[
        for (final a in assessments)
          Text(
            "${a['kind'] == 'first'
                ? t('First answer', 'पहला उत्तर', 'पहिले उत्तर')
                : a['kind'] == 'recall'
                ? t('Recall', 'पुनः जाँच', 'पुन्हा तपासणी')
                : t('Retry', 'फिर प्रयास', 'पुन्हा प्रयत्न')}  ${a['correct'] ? '✓' : t('Review', 'जाँचें', 'तपासा')}",
          ),
      ],
      TextButton(
        onPressed: locked
            ? null
            : () {
                text.clear();
                cash.clear();
                requests.clear();
                editing = false;
                voice = false;
                load(null);
              },
        child: Text(
          t('Choose another offer', 'दूसरा प्रस्ताव चुनें', 'दुसरी ऑफर निवडा'),
        ),
      ),
    ];
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: SafarTitle(
        3,
        t('Understand loan', 'लोन समझें', 'कर्ज समजून घ्या'),
      ),
      actions: [
        IconButton(
          tooltip: t('Refresh', 'फिर देखें', 'पुन्हा तपासा'),
          onPressed: locked ? null : () => load(doc?['id'] ?? widget.sessionId),
          icon: const Icon(Icons.refresh),
        ),
      ],
    ),
    body: SafeArea(
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 680),
          child: ListView(
            padding: const EdgeInsets.all(20),
            children: [
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 14),
                child: Text(
                  t(
                    'Simulation • No borrowing or payments',
                    'डेमो • कोई ऋण या भुगतान नहीं',
                    'डेमो • कर्ज किंवा पेमेंट होत नाही',
                  ),
                ),
              ),
              if (busy) const LinearProgressIndicator(),
              if (doc == null && offers.isEmpty && !busy)
                SafarPrompt(
                  spot: 3,
                  title: t(
                    'No offers available',
                    'कोई प्रस्ताव उपलब्ध नहीं',
                    'ऑफर उपलब्ध नाही',
                  ),
                  detail: error.isNotEmpty
                      ? error
                      : t(
                          'Check back later for demo offers.',
                          'डेमो प्रस्ताव बाद में देखें।',
                          'डेमो ऑफर नंतर तपासा.',
                        ),
                  action: t(
                    'Try again',
                    'फिर कोशिश करें',
                    'पुन्हा प्रयत्न करा',
                  ),
                  icon: Icons.refresh,
                  onPressed: () => load(widget.sessionId),
                )
              else if (error.isNotEmpty)
                SafarNotice(error, error: true),
              if (doc != null)
                ...journey(doc!)
              else
                for (final o in offers) ...[
                  Text(
                    o['lender_name'],
                    style: Theme.of(context).textTheme.titleLarge,
                  ),
                  SafarFigure(
                    t('Principal', 'मूलधन', 'मुद्दल'),
                    money(o['principal_paise']),
                    emphasis: true,
                  ),
                  SafarFigure(
                    t('Total repayment', 'कुल भुगतान', 'एकूण परतफेड'),
                    money(o['total_repayment_paise']),
                  ),
                  terms(o),
                  SafarAction(
                    t(
                      'Understand this offer',
                      'प्रस्ताव समझें',
                      'ऑफर समजून घ्या',
                    ),
                    locked ? null : () => start(o),
                  ),
                  const SizedBox(height: 18),
                ],
            ],
          ),
        ),
      ),
    ),
  );
}
