import 'package:saathi/core/theme/safar_art.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/storage/local_prefs.dart';
import '../../app/dashboard_shell.dart' show words;
import 'evidence_tile.dart';

import 'package:saathi/shared/case_coach.dart';
import 'package:dio/dio.dart';
import 'package:flutter/material.dart';

import '../../shared/speech_controls.dart';
import '../../shared/translations.dart';
import '../../shared/voice_api.dart';
import '../../shared/service_read.dart';
import '../../shared/widgets/safar_controls.dart';
import '../cases/saved_cases.dart';

class ClaimScreen extends ConsumerStatefulWidget {
  const ClaimScreen(this.id, {super.key});
  final String id;
  @override
  ConsumerState<ClaimScreen> createState() => _ClaimScreenState();
}

class _ClaimScreenState extends ConsumerState<ClaimScreen> {
  Map? doc;
  bool busy = false, stale = false;
  String? error;
  String get path => '/claims/${widget.id}';
  String t(String en, String hi, String mr) => tr(context, en, hi, mr);

  @override
  void initState() {
    super.initState();
    request();
  }

  Future<void> request({
    String? endpoint,
    Map? body,
    bool patch = false,
  }) async {
    if (busy) return;
    setState(() {
      busy = true;
      error = null;
    });
    try {
      if (endpoint != null) {
        await VoiceApi.call(
          endpoint,
          body: body,
          method: patch ? 'PATCH' : 'POST',
        );
      }
      if (!mounted) return;
      doc = await ref.read(serviceReadProvider)('/cases/claim/${widget.id}');
      stale = false;
    } catch (e) {
      if (!mounted) return;
      final invalid = e is DioException && e.response?.statusCode == 422;
      stale = !invalid;
      error = invalid
          ? t(
              'Check the field format and try again.',
              'जानकारी का प्रारूप जाँचें।',
              'तपशीलाचे स्वरूप तपासा.',
            )
          : t(
              'Refresh to see the latest saved version.',
              'नई स्थिति के लिए रीफ़्रेश करें।',
              'नवीन स्थितीसाठी रीफ्रेश करा.',
            );
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> edit(String key, String label, String value) async {
    final changed = await showDialog<String>(
      context: context,
      barrierDismissible: false,
      builder: (_) => _FieldEditor(label, value),
    );
    if (!mounted || changed == null || changed == value) return;
    await request(
      endpoint: path,
      patch: true,
      body: {
        'revision': doc!['revision'],
        'fields': {key: changed},
      },
    );
  }

  Future<void> submit(bool timeout) => request(
    endpoint: '$path/submit',
    body: {
      'revision': doc!['revision'],
      'confirmed': true,
      'key': 'claim-${widget.id}',
      'timeout': timeout,
    },
  );

  List<Widget> content(Map d) {
    final copy = words(ref.watch(languageProvider));
    final state = d['state'];
    final review = d['review'];
    final fields = review['fields'] as Map;
    final draft = state == 'draft';
    final locked = busy || stale;
    final labels = {
      'incident_date': t('Date', 'तारीख', 'तारीख') + ' (YYYY-MM-DD)',
      'location': t('Location', 'स्थान', 'ठिकाण'),
      'description': t('What happened', 'क्या हुआ', 'काय झाले'),
      'impact': t('Injury or damage', 'चोट या नुकसान', 'दुखापत किंवा नुकसान'),
      'incident_time': t('Time', 'समय', 'वेळ') + ' (HH:MM IST)',
      'evidence': t('Evidence', 'सबूत', 'पुरावा'),
      'hospital_name': t('Hospital', 'अस्पताल', 'रुग्णालय'),
      'vehicle_type': t('Vehicle', 'वाहन', 'वाहन'),
      'medical_expense': t(
        'Medical costs (₹)',
        'इलाज खर्च (₹)',
        'उपचार खर्च (₹)',
      ),
      'activity': t('Activity', 'गतिविधि', 'काम'),
    };
    final title = d['policy']['id'] == 'rider-accident'
        ? t('Rider accident', 'राइडर दुर्घटना', 'रायडर अपघात')
        : t('Incident report', 'घटना रिपोर्ट', 'घटना अहवाल');
    final summary = [
      title,
      caseLabel(context, state),
      for (final key in labels.keys)
        if ((fields[key] ?? '').isNotEmpty) '${labels[key]} • ${fields[key]}',
      if (d['reference'] != null) d['reference'],
    ].join('\n');
    return [
      Text(
        '$title • ${caseLabel(context, state)}',
        style: Theme.of(context).textTheme.titleLarge,
      ),
      Text(
        '${t("Last verified", "अंतिम जाँच", "शेवटची तपासणी")} ${localTime(d["verified_at"])}',
      ),
      if (d['receipt'] != null)
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: SelectableText(
              [
                d['receipt']['insurer'],
                d['reference'],
                localTime(d['receipt']['acknowledged_at']),
              ].join('\n'),
            ),
          ),
        ),
      if (d['applicant'] != null)
        Text(
          [
            d['applicant']['name'],
            d['applicant']['occupation'],
          ].where((s) => s != null && s != '').join(' • '),
        ),
      ListenButton(text: summary, enabled: !locked),
      CaseCoach('claim', widget.id, d['revision'], enabled: !locked),
      if ((review['conflicts'] ?? []).isNotEmpty)
        Text(
          t(
            'Resolve conflicting details before submission',
            'भेजने से पहले विरोधी जानकारी ठीक करें',
            'पाठवण्यापूर्वी विसंगती दूर करा',
          ),
        ),
      if (draft)
        Text(
          t(
            'Tap a field to edit. * Required',
            'बदलने के लिए चुनें। * ज़रूरी',
            'बदलण्यासाठी निवडा. * आवश्यक',
          ),
        ),
      for (final entry in labels.entries)
        if (draft || (fields[entry.key] ?? '').isNotEmpty)
          ListTile(
            title: Text(
              entry.value +
                  ([
                        'incident_date',
                        'location',
                        'description',
                        'impact',
                      ].contains(entry.key)
                      ? ' *'
                      : ''),
            ),
            subtitle: Text(
              (review['conflicts'] ?? []).contains(entry.key)
                  ? t('Conflicting answers', 'विरोधी जवाब', 'विसंगत उत्तरे')
                  : (review['deferred'] ?? []).contains(entry.key)
                  ? t('Deferred', 'बाद में', 'नंतर')
                  : (fields[entry.key] ?? '').isEmpty
                  ? '—'
                  : fields[entry.key],
            ),
            trailing: draft ? const Icon(Icons.edit_outlined) : null,
            onTap: draft && !locked
                ? () => edit(entry.key, entry.value, fields[entry.key] ?? '')
                : null,
          ),
      const Divider(),
      Text(
        copy(
          'Claim documents|दावे के दस्तावेज़|दाव्याची कागदपत्रे|Claim ke documents',
        ),
        style: Theme.of(context).textTheme.titleMedium,
      ),
      Text(
        copy(
          'Files are saved on the demo server. Use redacted copies. Nothing is sent to an insurer.|फ़ाइलें डेमो सर्वर पर रहेंगी। निजी जानकारी छिपाएँ। बीमा कंपनी को कुछ नहीं भेजा जाता।|फाइल डेमो सर्व्हरवर राहील. खाजगी माहिती झाका. विमा कंपनीला काहीही पाठवले जात नाही.|Files demo server par rahengi. Private details chhupa dein. Insurer ko kuch nahi bheja jayega.',
        ),
      ),
      for (final item in d['checklist'])
        EvidenceTile(
          key: ValueKey(item['id']),
          path: '$path/files/${item["id"]}',
          revision: d['revision'],
          meta: d['uploads']?[item['id']],
          placeholder: item['attached'] == true,
          label: copy(
            item['id'] == 'medical_bill'
                ? 'Medical bill|इलाज का बिल|उपचाराचे बिल|Medical bill'
                : 'Incident photo|घटना की तस्वीर|घटनेचा फोटो|Incident ki photo',
          ),
          locked: locked,
          editable: draft || state == 'needs_info',
          reload: () => request(),
        ),
      if (draft && review['ready']) ...[
        FilledButton(
          onPressed: locked ? null : () => submit(false),
          child: Text(
            t(
              'Confirm simulated submission',
              'डेमो दावा भेजें',
              'डेमो दावा पाठवा',
            ),
          ),
        ),
        TextButton(
          onPressed: locked ? null : () => submit(true),
          child: Text(
            t(
              'Confirm with simulated timeout',
              'देरी के साथ भेजें',
              'विलंबासह पाठवा',
            ),
          ),
        ),
      ],
      if (state == 'pending_ack')
        FilledButton(
          onPressed: locked ? null : () => submit(false),
          child: Text(
            t('Retry acknowledgement', 'फिर पुष्टि लें', 'पुन्हा पोच मिळवा'),
          ),
        ),
      if (state == 'acknowledged')
        FilledButton(
          onPressed: locked
              ? null
              : () => request(
                  endpoint: '/demo/advance',
                  body: {'claim_id': widget.id, 'revision': d['revision']},
                ),
          child: Text(
            t(
              'Simulate insurer review',
              'डेमो जाँच शुरू करें',
              'डेमो तपासणी सुरू करा',
            ),
          ),
        ),
      const Divider(),
      for (final event in d['timeline'])
        Text(
          '${localTime(event["at"])} • ${caseLabel(context, event["status"])}',
        ),
    ];
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: SafarTitle(4, caseLabel(context, 'claim')),
      actions: [
        IconButton(
          onPressed: busy ? null : () => request(),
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
              Text(
                t(
                  'Simulation only • No real claim is filed',
                  'केवल डेमो • असली दावा दर्ज नहीं होगा',
                  'फक्त डेमो • खरा दावा नोंदवला जाणार नाही',
                ),
              ),
              if (busy) const LinearProgressIndicator(),
              if (error != null)
                SafarNotice(
                  error!,
                  error: true,
                  action: t('Refresh', 'फिर देखें', 'पुन्हा तपासा'),
                  onPressed: busy ? null : () => request(),
                ),
              if (doc != null) ...content(doc!),
            ],
          ),
        ),
      ),
    ),
  );
}

class _FieldEditor extends StatefulWidget {
  const _FieldEditor(this.label, this.value);
  final String label, value;
  @override
  State<_FieldEditor> createState() => _EditorState();
}

class _EditorState extends State<_FieldEditor> {
  late final controller = TextEditingController(text: widget.value);
  bool active = false, uncertain = false;
  @override
  void dispose() {
    controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    scrollable: true,
    title: Text(widget.label),
    content: Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        TextField(
          controller: controller,
          onChanged: (_) => setState(() => uncertain = false),
          enabled: !active,
          minLines: 1,
          maxLines: 5,
        ),
        if (uncertain)
          TextButton(
            onPressed: () => setState(() => uncertain = false),
            child: Text(
              tr(context, 'Transcript checked', 'जाँच लिया', 'तपासले'),
            ),
          ),
        VoiceInput(
          controller: controller,
          onVoice: () {},
          onUncertain: (v) => setState(() => uncertain = v),
          onActivity: (v) => setState(() => active = v),
        ),
      ],
    ),
    actions: [
      TextButton(
        onPressed: () => Navigator.pop(context),
        child: Text(MaterialLocalizations.of(context).cancelButtonLabel),
      ),
      FilledButton(
        onPressed: active || uncertain
            ? null
            : () => Navigator.pop(context, controller.text.trim()),
        child: Text(tr(context, 'Save', 'सहेजें', 'जतन करा')),
      ),
    ],
  );
}
