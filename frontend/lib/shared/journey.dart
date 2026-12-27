import 'package:saathi/core/theme/safar_art.dart';
import 'package:saathi/shared/case_coach.dart';

import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:dio/dio.dart';
import 'package:uuid/uuid.dart';

import '../core/storage/local_prefs.dart';
import '../features/ai_services/offline_emergency_service.dart';
import '../l10n/app_localizations.dart';
import 'voice_api.dart';
import 'service_read.dart';
import 'widgets/safar_controls.dart';
import '../app/dashboard_shell.dart' show words;

import 'translations.dart';
import 'speech_controls.dart';
import '../features/loan/loan_journey.dart';
import '../features/home/cash_flow.dart' show money;
import '../features/cases/saved_cases.dart' show caseLabel, localTime;
export 'translations.dart';

class Journey extends ConsumerStatefulWidget {
  final String mode;
  final String? caseId;
  const Journey(this.mode, {super.key, this.caseId});
  @override
  ConsumerState<Journey> createState() => _Journey();
}

class _Journey extends ConsumerState<Journey> {
  final input = TextEditingController();
  final scroll = ScrollController();
  final emergency = OfflineEmergencyService();
  bool urgent = false;
  late String mode = widget.mode;
  String message = '',
      error = '',
      session = '',
      resolution = 'investigate',
      request = const Uuid().v4(),
      verified = '';
  bool busy = false, recording = false, voice = false;
  Map? ticket;
  bool editing = false, uncertain = false;
  String policy = 'rider-accident';
  int? sessionRevision;
  void conversation(Map r) {
    session = r['id'];
    sessionRevision = r['revision'];
    message = [r['reply'], ...(r['fields'] as Map).values].join('\n');
  }

  Future<void> resume() async {
    if (mode == 'insurance') {
      conversation(
        await ref.read(serviceReadProvider)('/sessions/${widget.caseId}'),
      );
    } else {
      ticket = await ref.read(serviceReadProvider)('/tickets/${widget.caseId}');
    }
  }

  Future<void> openDraft() async {
    final result = await VoiceApi.call(
      '/claims',
      body: {
        'policy_id': policy,
        'session_id': session,
        'session_revision': sessionRevision,
        'reuse_session': true,
      },
    );
    if (mounted) context.pushReplacement("/insurance/claims/${result['id']}");
  }

  Future<void> revise(Map changes) async {
    final d = ticket!;
    final incoming = changes['answer'] ?? changes['text'];
    if (incoming is String) {
      final risk = await emergency.evaluate(incoming, language: lang);
      if (!mounted) return;
      if (risk.emergency) setState(() => urgent = true);
    }
    ticket = await VoiceApi.call(
      "/tickets/${d['id']}",
      method: 'PATCH',
      body: {'revision': d['revision'], ...changes},
    );
    if (!mounted) return;
    input.clear();
    urgent = false;
    editing = false;
    voice = false;
  }

  List items = [];
  String get lang => ref.read(languageProvider).code;
  String get locale => lang == 'hinglish' ? 'hi-IN' : '$lang-IN';
  String t(String a, String b, String c) => tr(context, a, b, c);
  @override
  void initState() {
    super.initState();
    if (widget.caseId != null) {
      scheduleMicrotask(() => run(resume));
    } else if (mode == 'tickets') {
      scheduleMicrotask(() => run(load));
    }
  }

  @override
  void dispose() {
    scroll.dispose();
    input.dispose();
    super.dispose();
  }

  Future<void> run(Future<void> Function() work) async {
    if (!mounted || busy) return;
    setState(() {
      busy = true;
      error = '';
    });
    try {
      await work();
    } catch (e) {
      if (mounted) {
        final status = e is DioException ? e.response?.statusCode : null;
        error = status == 409
            ? t(
                'This case changed. Reload before continuing.',
                'केस बदल गया। फिर लोड करें।',
                'प्रकरण बदलले. पुन्हा लोड करा.',
              )
            : status == 422
            ? t(
                'Check the details and try again.',
                'जानकारी जाँचें और फिर कोशिश करें।',
                'तपशील तपासा आणि पुन्हा प्रयत्न करा.',
              )
            : t(
                'Couldn’t connect. Check your connection and try again.',
                'कनेक्शन नहीं हुआ। इंटरनेट जाँचें और फिर कोशिश करें।',
                'जोडणी झाली नाही. इंटरनेट तपासा आणि पुन्हा प्रयत्न करा.',
              );
      }
    } finally {
      if (mounted) {
        setState(() => busy = false);
        if (scroll.hasClients &&
            (error.isNotEmpty ||
                urgent ||
                message.isNotEmpty ||
                ticket != null))
          scroll.jumpTo(0);
      }
    }
  }

  Widget play(String text) =>
      ListenButton(text: text, enabled: !busy && !recording);
  Widget voiceControl() => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      if (uncertain)
        TextButton(
          onPressed: busy || recording
              ? null
              : () => setState(() => uncertain = false),
          child: Text(
            t(
              'I checked the transcript',
              'मैंने शब्द जाँचे',
              'मी मजकूर तपासला',
            ),
          ),
        ),
      VoiceInput(
        controller: input,
        enabled: !busy,
        onUncertain: (v) => setState(() => uncertain = v),
        onActivity: (v) {
          if (mounted) setState(() => recording = v);
        },
        onVoice: () {
          voice = true;
          request = const Uuid().v4();
          final value = input.text;
          emergency.evaluate(value, language: lang).then((r) {
            if (mounted && input.text == value && r.emergency)
              setState(() => urgent = true);
          });
        },
      ),
    ],
  );
  Future<void> load() async {
    final data = await ref.read(serviceReadProvider)('/tickets');
    items = data['items'];
    verified = data['verified_at'];
    ticket = null;
    urgent = false;
    editing = false;
    input.clear();
    mode = 'tickets';
  }

  List<Map> recent = [];
  Future<void> showRecent() async {
    final data = await ref.read(serviceReadProvider)('/cases');
    if (!mounted) return;
    recent = (data['items'] as List).whereType<Map>().take(3).toList();
    message = words(ref.read(languageProvider))(
      recent.isEmpty
          ? 'No saved cases yet|अभी कोई केस नहीं है|अजून प्रकरणे नाहीत|Abhi koi case nahi hai'
          : 'Choose a case to continue|जारी रखने के लिए केस चुनें|पुढे जाण्यासाठी प्रकरण निवडा|Aage badhne ke liye case chuno',
    );
  }

  Future<bool> missedWork(String text) async {
    final query = text.toLowerCase().replaceAllMapped(
      RegExp('[०-९]'),
      (m) => (m[0]!.codeUnitAt(0) - 0x966).toString(),
    );
    final matches = RegExp(r'(?:^|[^\d.,])(\d+)\s*(?:days?\b|din\b|दिन|दिवस)')
        .allMatches(query)
        .toList();
    if (matches.length != 1 ||
        !RegExp(
          r'miss|without work|cannot work|off work|days? off|no work|काम नहीं|काम न|सुट्टी|छुट्टी|kaam nahi|chhutti',
        ).hasMatch(query))
      return false;
    final days = int.tryParse(matches.single[1]!);
    if (days == null || days < 1) return false;
    final t4 = words(ref.read(languageProvider));
    final result = await VoiceApi.call('/me/dashboard');
    if (!mounted) return true;
    final plan = result['plan'] as Map?;
    mode = 'speak';
    if (plan == null) {
      message = t4(
        'Save an EMI plan on Home first.|पहले होम पर किस्त योजना सहेजें।|आधी मुख्यपृष्ठावर हप्ता योजना जतन करा.|Pehle Home par EMI plan save karo.',
      );
    } else if (days > (plan['workdays'] as int)) {
      message = t4(
        'That exceeds your planned workdays. Review your plan.|यह तय काम के दिनों से अधिक है। योजना जाँचें।|हे नियोजित कामाच्या दिवसांपेक्षा जास्त आहे. योजना तपासा.|Itne din plan mein nahi hain. Plan dekho.',
      );
    } else {
      final left = (plan['workdays'] as int) - days;
      final net = (plan['income'] as int) - (plan['cost'] as int);
      final remaining =
          (plan['balance'] as int) +
          left * net -
          (plan['bills'] as int) -
          (plan['emi_paise'] as int) / 100;
      message = [
        t4(
              'Estimated workdays left|काम के शेष दिन|उरलेले कामाचे दिवस|Bache hue kaam ke din',
            ) +
            ' $left',
        t4(
              remaining < 0
                  ? 'EMI shortfall|किस्त में कमी|हप्त्यासाठी कमी|EMI mein kami'
                  : 'After EMI|किस्त के बाद|हप्त्यानंतर|EMI ke baad',
            ) +
            ' ' +
            money(remaining.abs()),
        t4(
          'Assumes no work costs on missed days. Plan unchanged.|छुट्टी पर काम का खर्च शून्य माना है। योजना नहीं बदली।|सुट्टीच्या दिवशी कामाचा खर्च शून्य धरला आहे. योजना बदललेली नाही.|Chhutti par work cost zero maana hai. Plan nahi badla.',
        ),
      ].join('\n');
    }
    input.clear();
    return true;
  }

  Future<void> send() async {
    final text = input.text.trim();
    if (text.isEmpty) return;
    if (['speak', 'checker', 'complaint', 'insurance'].contains(mode)) {
      final check = await emergency.evaluate(text, language: lang);
      if (!mounted) return;
      setState(() {
        urgent = check.emergency;
        if (urgent && mode == 'speak') mode = 'complaint';
      });
    }
    if (mode == 'speak') {
      recent = [];
      message = '';
      final r = await VoiceApi.call(
        '/ai/intent/route',
        body: {'utterance': text, 'language': lang},
      );
      if (!mounted) return;
      urgent = urgent || r['emergency_triggered'] == true;
      mode = r['emergency_triggered'] == true
          ? 'complaint'
          : switch (r['intent']) {
              'LOAN' => 'loan',
              'INSURANCE' => 'insurance',
              'TRACK_CASE' => 'history',
              'FRAUD_LOST_MONEY' || 'PAYMENT_COMPLAINT' => 'complaint',
              'FRAUD_CHECK' => 'checker',
              _ => 'speak',
            };
      if (!urgent &&
          (mode == 'loan' ||
              (mode == 'speak' &&
                  RegExp(
                    'emi|किस्त|हप्ता',
                    caseSensitive: false,
                  ).hasMatch(text))) &&
          await missedWork(text))
        return;
      if (mode == 'speak') {
        message = t('Choose a topic', 'विषय चुनें', 'विषय निवडा');
        return;
      }
    }
    if (mode == 'history') {
      mode = 'speak';
      input.clear();
      await showRecent();
      return;
    }
    if (mode == 'complaint') {
      ticket = await VoiceApi.call(
        '/tickets',
        body: {
          'request_id': request,
          'text': text,
          'language': lang,
          'resolution': resolution,
        },
      );
      if (mounted) input.clear();
      return;
    }
    if (mode == 'insurance') {
      final r = await VoiceApi.call(
        session.isEmpty ? '/claims/extract' : '/sessions/$session/messages',
        body: {
          'text': text,
          'source': voice ? 'reviewed_voice' : 'typed',
          if (session.isNotEmpty) 'expected_revision': sessionRevision,
          if (session.isEmpty) 'language': lang == 'hinglish' ? lang : locale,
        },
      );
      if (!mounted) return;
      conversation(r);
      input.clear();
      voice = false;
    } else if (mode == 'loan') {
      return;
    } else {
      final r = await VoiceApi.call(
        '/ai/fraud/analyze',
        body: {'text': text, 'language': lang},
      );
      if (mounted) {
        urgent =
            urgent || r['emergency'] == true || r['risk_tier'] == 'HIGH_RISK';
        message = [
          label(r['risk_tier']),
          ...r['recommended_actions'],
        ].join('\n');
      }
    }
  }

  String label(String key) => switch (key) {
    'review' => t('Review draft', 'मसौदा जाँचें', 'मसुदा तपासा'),
    'pending_ack' => t(
      'Awaiting acknowledgement',
      'पुष्टि बाकी है',
      'पोच बाकी आहे',
    ),
    'acknowledged' => t(
      'Received by support',
      'शिकायत प्राप्त हुई',
      'तक्रार मिळाली',
    ),
    'escalated' => t(
      'Escalated for review',
      'वरिष्ठ टीम को भेजा',
      'वरिष्ठांकडे पाठवले',
    ),
    'resolution_proposed' => t('Review response', 'जवाब जाँचें', 'उत्तर तपासा'),
    'resolved' => t('Resolved', 'समाधान हुआ', 'निराकरण झाले'),
    'refund' => t('Request refund', 'रिफंड का अनुरोध', 'परतावा मागा'),
    'correct' => t('Correct a charge', 'शुल्क सुधारें', 'शुल्क दुरुस्त करा'),
    'investigate' => t('Investigate', 'जाँच करें', 'चौकशी करा'),
    'HIGH_RISK' => t('High risk', 'उच्च जोखिम', 'मोठा धोका'),
    'SUSPICIOUS' => t('Suspicious', 'संदिग्ध', 'संशयास्पद'),
    'NO_OBVIOUS_INDICATORS' => t(
      'No obvious signs. Verify independently.',
      'स्पष्ट संकेत नहीं। खुद जाँचें।',
      'स्पष्ट संकेत नाहीत. खात्री करा.',
    ),
    'ORDINARY_PAYMENT_DISPUTE' => t(
      'Payment dispute',
      'भुगतान विवाद',
      'पेमेंट वाद',
    ),
    'UNAUTHORIZED_TRANSACTION' => t(
      'Unauthorized transaction',
      'अनधिकृत लेनदेन',
      'अनधिकृत व्यवहार',
    ),
    'DECEPTION_PAYMENT' => t(
      'Payment under deception',
      'धोखे से भुगतान',
      'फसवून पेमेंट',
    ),
    'ATTEMPTED_SCAM' => t('Possible scam', 'संभव धोखाधड़ी', 'संभाव्य फसवणूक'),
    _ => t('More details needed', 'अधिक जानकारी चाहिए', 'अधिक माहिती हवी'),
  };
  String stamp(String v) =>
      DateTime.parse(v).toLocal().toString().substring(0, 16);
  Widget action(String title, VoidCallback fn) => Padding(
    padding: const EdgeInsets.only(top: 10),
    child: FilledButton(
      onPressed: busy || recording || uncertain ? null : fn,
      child: Text(title),
    ),
  );
  Widget receipt(Map d) {
    final state = d['state'];
    final details = [
      label(state),
      label(d['category']),
      label(d['risk']),
      d['narrative'],
      label(d['resolution']),
      if (d['next_step'] != null && d['next_step'] != d['next_question'])
        d['next_step'],
      if (d['masked_transaction_ref'] != null) d['masked_transaction_ref'],
      if (d['amount_paise'] != null) "₹${d['amount_paise'] / 100}",
      if (d['date'] != null) d['date'],
      if (d['time'] != null) d['time'],
    ].join('\n');
    Widget change(String op, String title, {bool timeout = false}) => action(
      title,
      () => run(() async {
        ticket = await VoiceApi.call(
          "/tickets/${d['id']}",
          body: {
            'action': op,
            if (timeout) 'timeout': true,
            'revision': d['revision'],
            'confirmed': op == 'confirm' || op == 'accept',
          },
        );
      }),
    );
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            SafarCaption(label(state)),
            const SizedBox(height: 8),
            Text(
              label(d['category']),
              style: Theme.of(context).textTheme.titleLarge,
            ),
            const SizedBox(height: 8),
            SelectableText(
              d['narrative'] ?? '',
              style: Theme.of(context).textTheme.bodyLarge,
            ),
            const SizedBox(height: 10),
            SafarFigure(t('Risk', 'जोखिम', 'धोका'), label(d['risk'])),
            SafarFigure(
              t('Request', 'अनुरोध', 'विनंती'),
              label(d['resolution']),
            ),
            if (d['next_step'] != null && d['next_step'] != d['next_question'])
              SafarNotice(d['next_step']),
            if (d['masked_transaction_ref'] != null)
              SelectableText(d['masked_transaction_ref']),
            if (d['amount_paise'] != null)
              SafarFigure(
                t('Amount', 'राशि', 'रक्कम'),
                "₹${(d['amount_paise'] / 100).toStringAsFixed(2)}",
                emphasis: true,
              ),
            if (d['date'] != null || d['time'] != null)
              Text([d['date'], d['time']].whereType<String>().join(' · ')),
            if (d['events'] is List && d['events'].isNotEmpty)
              ExpansionTile(
                title: Text(
                  words(ref.watch(languageProvider))(
                    'Ticket history|टिकट का इतिहास|तिकिटाचा इतिहास|Ticket ki history',
                  ),
                ),
                children: [
                  for (final event
                      in (d['events'] as List)
                          .whereType<Map>()
                          .toList()
                          .reversed)
                    ListTile(
                      leading: const Icon(Icons.history),
                      title: Text(label(event['state'])),
                      subtitle: Text(stamp(event['at'])),
                    ),
                ],
              ),
            play(details),
            if (!editing)
              CaseCoach(
                'ticket',
                d['id'],
                d['revision'],
                enabled: !busy && !recording,
              ),
            if (d['applicant'] != null) Text(d['applicant']['name']),
            if (d['verified_at'] != null)
              Text(
                t('Last verified ', 'अंतिम जाँच ', 'शेवटची तपासणी ') +
                    stamp(d['verified_at']),
              ),
            if (d['guidance_state'] == 'display_required' &&
                state == 'review' &&
                !editing)
              change(
                'guidance_seen',
                t(
                  'I read the safety steps',
                  'मैंने सुरक्षा निर्देश पढ़े',
                  'मी सुरक्षा सूचना वाचल्या',
                ),
              ),
            if (d['intake'] == 'review_with_skips' && state == 'review')
              Text(
                t(
                  'Some details were skipped. Review before sending.',
                  'कुछ जानकारी छोड़ी गई है। भेजने से पहले जाँचें।',
                  'काही तपशील वगळले. पाठवण्याआधी तपासा.',
                ),
              ),
            if (state == 'review') ...[
              Text(
                t(
                  'This demo does not file an official report.',
                  'यह डेमो आधिकारिक रिपोर्ट दर्ज नहीं करता।',
                  'या डेमोमधून अधिकृत तक्रार दाखल होत नाही.',
                ),
              ),
              if (d['can_confirm'] == true && !editing && input.text.isEmpty)
                change(
                  'confirm',
                  t(
                    'Confirm simulated submission',
                    'डेमो शिकायत भेजें',
                    'डेमो तक्रार पाठवा',
                  ),
                ),
              if (d['can_confirm'] == true && !editing && input.text.isEmpty)
                change(
                  'confirm',
                  t(
                    'Confirm with simulated timeout',
                    'डेमो में देरी दिखाएँ',
                    'विलंब दाखवा',
                  ),
                  timeout: true,
                ),
              if (!editing)
                TextButton(
                  onPressed: busy || recording
                      ? null
                      : () => setState(() {
                          editing = true;
                          input.text = d['narrative'];
                          resolution = d['resolution'];
                        }),
                  child: Text(t('Edit draft', 'मसौदा बदलें', 'मसुदा बदला')),
                ),
              if (editing || d['next_field'] != null) ...[
                if (editing)
                  Wrap(
                    children: [
                      for (final r in ['investigate', 'correct', 'refund'])
                        ChoiceChip(
                          label: Text(label(r)),
                          selected: resolution == r,
                          onSelected: busy || recording
                              ? null
                              : (_) => setState(() => resolution = r),
                        ),
                    ],
                  )
                else ...[
                  Text(d['next_question'] ?? ''),
                  if (d['next_question'] != null) play(d['next_question']),
                ],
                voiceControl(),
                TextField(
                  controller: input,
                  onChanged: (_) => setState(() => uncertain = false),
                  enabled: !recording && !busy,
                  maxLines: 4,
                  minLines: 1,
                  decoration: InputDecoration(
                    labelText: t('Details', 'जानकारी', 'तपशील'),
                  ),
                ),
                action(
                  t('Save details', 'सहेजें', 'जतन करा'),
                  () => run(
                    () => revise(
                      editing
                          ? {'text': input.text, 'resolution': resolution}
                          : {'answer': input.text},
                    ),
                  ),
                ),
                if (editing)
                  action(
                    t('Cancel edit', 'रद्द करें', 'रद्द करा'),
                    () => setState(() {
                      editing = false;
                      uncertain = false;
                      input.clear();
                    }),
                  )
                else
                  action(
                    t('I don’t know', 'पता नहीं', 'माहीत नाही'),
                    () => run(() => revise({'skip': true})),
                  ),
              ],
            ] else if (state == 'pending_ack') ...[
              change(
                'confirm',
                t(
                  'Retry acknowledgement',
                  'फिर पुष्टि लें',
                  'पुन्हा पोच मिळवा',
                ),
              ),
            ] else ...[
              if (d['receipt'] != null) ...[
                Text(
                  "${t('Submitted', 'भेजा गया', 'पाठवले')} • ${stamp(d['receipt']['submitted_at'])}",
                ),
                Text(
                  "${t('Received', 'प्राप्त', 'मिळाले')} • ${stamp(d['receipt']['acknowledged_at'])}",
                ),
              ],
              SelectableText(
                "${d['reference']} • ${t('Demo support', 'डेमो सहायता', 'डेमो मदत')}",
              ),
              Text(
                t('Response deadline ', 'जवाब की सीमा ', 'उत्तराची मुदत ') +
                    stamp(d['deadline']),
              ),

              if (state == 'acknowledged')
                change(
                  'advance',
                  t(
                    'Simulate missed deadline',
                    'समय सीमा पार करें',
                    'मुदत ओलांडून दाखवा',
                  ),
                ),
              if (state == 'resolution_proposed') ...[
                Text(d['proposal']['message']),
                change(
                  'accept',
                  t('Accept demo closure', 'डेमो बंद करें', 'डेमो बंद करा'),
                ),
              ],
              if (state == 'resolved' || state == 'resolution_proposed')
                change(
                  'reopen',
                  t('Reopen ticket', 'फिर खोलें', 'पुन्हा उघडा'),
                ),
              if (state == 'acknowledged' || state == 'escalated')
                change(
                  'resolve',
                  t('Simulate resolution', 'समाधान दिखाएँ', 'निराकरण दाखवा'),
                ),
            ],
            if (!editing && input.text.isEmpty)
              action(
                t('Refresh tickets', 'टिकट देखें', 'तिकिटे तपासा'),
                () => run(load),
              ),
          ],
        ),
      ),
    );
  }

  Widget intake(AppLocalizations l, Map<String, String> topics) {
    final c = Theme.of(context).colorScheme;
    final question = switch (mode) {
      'checker' => t(
        'What did the message say?',
        'संदेश में क्या लिखा था?',
        'संदेशात काय लिहिले होते?',
      ),
      'insurance' => t('What happened?', 'क्या हुआ था?', 'काय झाले?'),
      'complaint' => t(
        'Tell us about the issue',
        'समस्या के बारे में बताएं',
        'समस्या सांगा',
      ),
      _ => l.speakPromptTitle,
    };
    final hint = switch (mode) {
      'checker' => t(
        'Paste or describe the message',
        'संदेश पेस्ट करें या बताएं',
        'संदेश पेस्ट करा किंवा सांगा',
      ),
      'insurance' => t(
        'Describe the incident',
        'घटना के बारे में बताएं',
        'घटनेचे वर्णन करा',
      ),
      'complaint' => t('Describe the problem', 'समस्या लिखें', 'समस्या लिहा'),
      _ => l.speakPromptHint,
    };
    final disabled =
        busy || recording || uncertain || input.text.trim().isEmpty;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const SizedBox(height: 8),
        SafarSection(question),
        const SizedBox(height: 16),
        voiceControl(),
        const SizedBox(height: 12),
        TextField(
          controller: input,
          enabled: !busy && !recording,
          textCapitalization: TextCapitalization.sentences,
          onChanged: (_) => setState(() {
            request = const Uuid().v4();
            uncertain = false;
            if (mode == 'checker') message = '';
          }),
          minLines: 3,
          maxLines: 7,
          decoration: InputDecoration(
            hintText: hint,
            hintMaxLines: 4,
            alignLabelWithHint: true,
          ),
        ),
        if (mode == 'complaint') ...[
          const SizedBox(height: 18),
          Text(
            t(
              'What would you like support to do?',
              'आप क्या मदद चाहते हैं?',
              'तुम्हाला कोणती मदत हवी आहे?',
            ),
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: 6),
          Wrap(
            spacing: 8,
            runSpacing: 4,
            children: [
              for (final r in ['investigate', 'refund', 'correct'])
                ChoiceChip(
                  label: Text(label(r)),
                  selected: resolution == r,
                  onSelected: busy || recording
                      ? null
                      : (_) => setState(() {
                          resolution = r;
                          request = const Uuid().v4();
                        }),
                ),
            ],
          ),
        ],
        const SizedBox(height: 16),
        SafarAction(
          mode == 'complaint'
              ? label('review')
              : mode == 'checker'
              ? t('Check message', 'संदेश जाँचें', 'संदेश तपासा')
              : t('Continue', 'आगे बढ़ें', 'पुढे जा'),
          disabled
              ? null
              : () {
                  FocusScope.of(context).unfocus();
                  run(send);
                },
          busy: busy,
        ),
        if (mode == 'checker' && message.isNotEmpty)
          action(
            t(
              'Use this report for a support draft',
              'इससे शिकायत बनाएँ',
              'यावरून तक्रार बनवा',
            ),
            () => setState(() {
              mode = 'complaint';
              message = '';
              request = const Uuid().v4();
            }),
          ),
        if (mode == 'speak' || mode == 'checker') ...[
          const SizedBox(height: 26),
          SafarCaption(
            t('Choose a topic', 'विषय चुनें', 'विषय निवडा'),
            color: c.onSurfaceVariant,
          ),
          const SizedBox(height: 8),
          for (final entry in topics.entries)
            SafarRow(
              entry.value,
              compact: true,
              leading: SafarSpot(switch (entry.key) {
                'loan' => 3,
                'insurance' => 4,
                'checker' => 5,
                _ => 8,
              }, 42),
              onTap: busy || recording
                  ? null
                  : () => setState(() {
                      urgent = false;
                      mode = entry.key;
                      message = '';
                      error = '';
                      recent = [];
                      request = const Uuid().v4();
                      if (scroll.hasClients) scroll.jumpTo(0);
                    }),
            ),
        ],
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    if (mode == 'loan') return LoanJourney(initialText: input.text);
    final l = AppLocalizations.of(context);
    final topics = {
      'insurance': l.insuranceModuleTitle,
      'loan': l.loanModuleTitle,
      'checker': l.scamTileTitle,
      'complaint': t('Report an issue', 'शिकायत करें', 'तक्रार करा'),
    };
    return Scaffold(
      appBar: AppBar(
        title: SafarTitle(
          switch (mode) {
            'insurance' => 4,
            'checker' => 5,
            'tickets' || 'complaint' => 8,
            _ => 6,
          },
          topics[mode] ??
              (mode == 'tickets'
                  ? t('Support tickets', 'मेरी शिकायतें', 'माझ्या तक्रारी')
                  : l.navSpeak),
        ),
      ),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 680),
            child: ListView(
              controller: scroll,
              keyboardDismissBehavior: ScrollViewKeyboardDismissBehavior.onDrag,
              padding: const EdgeInsets.fromLTRB(20, 4, 20, 28),
              children: [
                if (mode == 'complaint' ||
                    mode == 'checker' ||
                    mode == 'tickets')
                  Padding(
                    padding: const EdgeInsets.only(bottom: 8),
                    child: Material(
                      color: Theme.of(context).colorScheme.surfaceContainerHigh,
                      borderRadius: BorderRadius.circular(16),
                      child: SafarRow(
                        t(
                          'Money taken? Contact your bank immediately.',
                          'पैसे कट गए? अभी बैंक से संपर्क करें।',
                          'पैसे गेले? त्वरित बँकेशी संपर्क करा.',
                        ),
                        leading: const SafarSpot(5, 42),
                        subtitle: '1930 · cybercrime.gov.in',
                        compact: true,
                        onTap: () => context.push('/emergency'),
                      ),
                    ),
                  ),
                Wrap(
                  alignment: WrapAlignment.spaceBetween,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  spacing: 8,
                  children: [
                    SafarCaption(l.simulationLabel),
                    if (mode == 'insurance' || mode == 'speak')
                      TextButton.icon(
                        onPressed: () => context.push('/emergency'),
                        icon: const Icon(Icons.phone_outlined, size: 18),
                        label: Text(l.emergencyBannerTitle),
                      )
                    else if (mode == 'tickets' && ticket == null)
                      TextButton.icon(
                        onPressed: busy ? null : () => run(load),
                        icon: const Icon(Icons.refresh_rounded),
                        label: Text(t('Refresh', 'फिर देखें', 'पुन्हा तपासा')),
                      ),
                  ],
                ),
                const SizedBox(height: 10),
                if (busy) const LinearProgressIndicator(),
                if (urgent ||
                    ticket?['emergency'] == true ||
                    ticket?['risk'] == 'HIGH_RISK')
                  FutureBuilder(
                    future: emergency.evaluate('', language: lang),
                    builder: (context, result) {
                      final guidance = [
                        '1930 • cybercrime.gov.in',
                        ...?result.data?.steps,
                      ].join('\n');
                      return Card(
                        child: Padding(
                          padding: const EdgeInsets.all(16),
                          child: Column(
                            children: [
                              SelectableText(guidance),
                              play(guidance),
                            ],
                          ),
                        ),
                      );
                    },
                  ),
                if (error.isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 12),
                    child: SafarNotice(error, error: true),
                  ),
                if (error.isNotEmpty &&
                    (widget.caseId != null ||
                        ticket != null ||
                        session.isNotEmpty))
                  action(
                    t('Reload', 'फिर लोड करें', 'पुन्हा लोड करा'),
                    () => run(() async {
                      if (ticket != null) {
                        ticket = await VoiceApi.call(
                          "/tickets/${ticket!['id']}",
                        );
                        editing = false;
                        if (mounted) input.clear();
                      } else if (session.isNotEmpty) {
                        conversation(await VoiceApi.call('/sessions/$session'));
                      } else {
                        await resume();
                      }
                    }),
                  ),
                if (ticket != null)
                  receipt(ticket!)
                else if (mode == 'tickets') ...[
                  if (verified.isNotEmpty)
                    Text(
                      t('Last verified ', 'अंतिम जाँच ', 'शेवटची तपासणी ') +
                          stamp(verified),
                    ),
                  if (items.isEmpty && !busy)
                    SafarPrompt(
                      spot: 8,
                      title: error.isEmpty
                          ? t(
                              'No support tickets yet',
                              'अभी कोई शिकायत नहीं',
                              'अजून तक्रारी नाहीत',
                            )
                          : t(
                              'Tickets unavailable',
                              'शिकायतें उपलब्ध नहीं',
                              'तक्रारी उपलब्ध नाहीत',
                            ),
                      detail: t(
                        'Open a draft to describe a payment issue or check back for updates.',
                        'भुगतान की समस्या लिखने के लिए मसौदा शुरू करें या अपडेट फिर देखें।',
                        'पेमेंटची समस्या लिहिण्यासाठी मसुदा सुरू करा किंवा नंतर अपडेट तपासा.',
                      ),
                      action: topics['complaint'],
                      onPressed: () => context.push('/suraksha/complaint'),
                    )
                  else if (items.isNotEmpty) ...[
                    for (final d in items)
                      Card(
                        child: SafarRow(
                          d['reference'] ?? label('review'),
                          subtitle: label(d['state']),
                          leading: const SafarSpot(8, 44),
                          onTap: busy ? null : () => setState(() => ticket = d),
                        ),
                      ),
                    action(
                      topics['complaint']!,
                      () => context.push('/suraksha/complaint'),
                    ),
                  ],
                ] else ...[
                  if (mode == 'speak') ...[
                    TextButton.icon(
                      icon: const Icon(Icons.history),
                      onPressed: busy || recording
                          ? null
                          : () => run(showRecent),
                      label: Text(
                        words(ref.watch(languageProvider))(
                          'Continue a saved case|पुराना केस खोलें|जुने प्रकरण उघडा|Purana case kholo',
                        ),
                      ),
                    ),
                    for (final item in recent)
                      ListTile(
                        title: Text(
                          [
                            caseLabel(context, item['kind']),
                            caseLabel(context, item['state']),
                          ].join(' · '),
                        ),
                        subtitle: Text(
                          [
                            if (item['reference'] != null) item['reference'],
                            localTime(item['updated_at']),
                          ].join(' · '),
                        ),
                        trailing: const Icon(Icons.chevron_right),
                        onTap: busy || recording
                            ? null
                            : () async {
                                await context.push(item['route']);
                                if (mounted) await run(showRecent);
                              },
                      ),
                    if (recent.isNotEmpty)
                      TextButton(
                        onPressed: () => context.push('/history'),
                        child: Text(l.navCases),
                      ),
                  ],
                  if (message.isNotEmpty) ...[
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(18),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Semantics(
                              liveRegion: true,
                              child: SelectableText(
                                message,
                                style: Theme.of(context).textTheme.bodyLarge,
                              ),
                            ),
                            play(message),
                          ],
                        ),
                      ),
                    ),
                    if (mode == 'insurance' && sessionRevision != null)
                      CaseCoach(
                        'session',
                        session,
                        sessionRevision!,
                        enabled: !busy && !recording,
                      ),
                    if (mode == 'insurance' && session.isNotEmpty) ...[
                      Wrap(
                        children: [
                          for (final id in ['rider-accident', 'rider-incident'])
                            ChoiceChip(
                              label: Text(
                                id == 'rider-accident'
                                    ? t('Accident', 'दुर्घटना', 'अपघात')
                                    : t('Incident', 'घटना', 'घटना'),
                              ),
                              selected: policy == id,
                              onSelected: busy || recording
                                  ? null
                                  : (_) => setState(() => policy = id),
                            ),
                        ],
                      ),
                      if (input.text.trim().isEmpty)
                        action(
                          t('Review claim', 'दावा जाँचें', 'दावा तपासा'),
                          () => run(openDraft),
                        ),
                    ],
                  ],
                  if (widget.caseId == null ||
                      mode != 'insurance' ||
                      session.isNotEmpty)
                    intake(l, topics),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class Emergency extends StatelessWidget {
  const Emergency({super.key});
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: SafarTitle(
        5,
        tr(context, 'Fraud help', 'धोखाधड़ी में मदद', 'फसवणूक मदत'),
      ),
    ),
    body: FutureBuilder<String>(
      future: rootBundle.loadString('assets/data/emergency_guidance.json'),
      builder: (context, s) {
        if (!s.hasData) {
          return const Center(
            child: SelectableText('1930 • cybercrime.gov.in'),
          );
        }
        final data = jsonDecode(
          s.data!,
        )['localized'][Localizations.localeOf(context).languageCode];
        final theme = Theme.of(context);
        final steps = data['urgent_steps'] as List;
        return ListView(
          padding: const EdgeInsets.fromLTRB(20, 8, 20, 28),
          children: [
            Text(data['title'], style: theme.textTheme.headlineSmall),
            const SizedBox(height: 16),
            Material(
              color: theme.colorScheme.surfaceContainerHigh,
              borderRadius: BorderRadius.circular(20),
              child: Padding(
                padding: const EdgeInsets.symmetric(
                  horizontal: 20,
                  vertical: 14,
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    SelectableText(
                      '1930',
                      style: theme.textTheme.headlineMedium?.copyWith(
                        fontSize: 40,
                        height: 1.12,
                        color: theme.colorScheme.primary,
                      ),
                    ),
                    SelectableText(
                      'cybercrime.gov.in',
                      style: theme.textTheme.titleMedium,
                    ),
                    const SizedBox(height: 8),
                    Text(
                      tr(
                        context,
                        'This guide does not call or report for you.',
                        'यह गाइड कॉल या रिपोर्ट नहीं करती।',
                        'हे मार्गदर्शन कॉल किंवा तक्रार करत नाही.',
                      ),
                      style: theme.textTheme.bodyMedium,
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
            for (final (index, step) in steps.indexed)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 11),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    CircleAvatar(
                      radius: 15,
                      backgroundColor: theme.colorScheme.primary,
                      foregroundColor: theme.colorScheme.onPrimary,
                      child: Text(
                        MaterialLocalizations.of(context)
                            .formatDecimal(index + 1),
                      ),
                    ),
                    const SizedBox(width: 13),
                    Expanded(
                      child: SelectableText(
                        step,
                        style: theme.textTheme.bodyLarge,
                      ),
                    ),
                  ],
                ),
              ),
          ],
        );
      },
    ),
  );
}
