import 'package:saathi/core/theme/safar_art.dart';

import '../../shared/push.dart';

import 'package:flutter/material.dart';

import '../../shared/translations.dart';
import '../../shared/voice_api.dart';
import '../../shared/service_read.dart';

import 'package:flutter_riverpod/flutter_riverpod.dart';

class RiderContext extends ConsumerStatefulWidget {
  const RiderContext(this.language, {super.key});
  final String language;
  @override
  ConsumerState<RiderContext> createState() => _ContextState();
}

class _ContextState extends ConsumerState<RiderContext> {
  final name = TextEditingController(),
      work = TextEditingController(),
      rows = TextEditingController();
  Map? profile;
  bool busy = false;
  String message = '';
  String t(String en, String hi, String mr) => tr(context, en, hi, mr);

  @override
  void initState() {
    super.initState();
    load();
  }

  @override
  void dispose() {
    name.dispose();
    work.dispose();
    rows.dispose();
    super.dispose();
  }

  int paise(String raw) {
    if (!RegExp(r'^\d{1,8}(\.\d{1,2})?$').hasMatch(raw))
      throw const FormatException();
    final parts = raw.split('.');
    return int.parse(parts.first) * 100 +
        (parts.length == 1 ? 0 : int.parse(parts.last.padRight(2, '0')));
  }

  List<Map> parse() {
    final result = <Map>[];
    for (final line in rows.text.trim().split('\n')) {
      if (line.trim().isEmpty) continue;
      final cells = line.trim().split(RegExp(r'[\s,]+'));
      if (cells.length != 3) throw const FormatException();
      result.add({
        'day': cells.first,
        'income_paise': paise(cells[1]),
        'expenses_paise': paise(cells[2]),
      });
    }
    return result;
  }

  Future<void> load({bool save = false, bool sample = false}) async {
    if (busy) return;
    setState(() {
      busy = true;
      message = '';
    });
    try {
      final path = sample
          ? '/me/context/sample?language=${widget.language}'
          : '/me/context';
      final result = (!save && !sample)
          ? await ref.read(serviceReadProvider)(path)
          : await VoiceApi.call(
              path,
              method: save ? 'PUT' : null,
              body: sample
                  ? {}
                  : save
                  ? {
                      'revision': profile!['revision'],
                      'name': name.text,
                      'occupation': work.text,
                      'language': widget.language,
                      'confirmed': true,
                      if (rows.text.trim().isNotEmpty) 'days': parse(),
                    }
                  : null,
            );
      if (!mounted) return;
      profile = result;
      name.text = result['name'];
      work.text = result['occupation'];
      rows.clear();
      if (save || sample)
        message = t(
          'Saved for new drafts and scenarios.',
          'नए मसौदों और गणना के लिए सहेजा।',
          'नवीन मसुदे आणि गणनेसाठी जतन केले.',
        );
    } catch (_) {
      if (mounted)
        message = t(
          'Check the dates and amounts or refresh the profile.',
          'तारीख और रकम जाँचें या फिर लोड करें।',
          'तारीख आणि रक्कम तपासा किंवा पुन्हा लोड करा.',
        );
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> newDemo() async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: Text(
          t(
            'Start a separate demo?',
            'नया डेमो शुरू करें?',
            'नवीन डेमो सुरू करायचा?',
          ),
        ),
        content: Text(
          t(
            'This replaces the login on this device. Old cases will be inaccessible.',
            'इस डिवाइस का लॉगिन बदल जाएगा। पुराने केस नहीं दिखेंगे।',
            'या डिव्हाइसचे लॉगिन बदलेल. जुनी प्रकरणे दिसणार नाहीत.',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(c, false),
            child: Text(MaterialLocalizations.of(c).cancelButtonLabel),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(c, true),
            child: Text(t('New demo', 'नया डेमो', 'नवीन डेमो')),
          ),
        ],
      ),
    );
    if (!mounted || ok != true) return;
    try {
      await PushService.instance.disable();
      await VoiceApi.newDemo();
      if (mounted) await load();
    } catch (_) {
      if (mounted)
        setState(
          () => message = t(
            'Login unavailable',
            'लॉगिन उपलब्ध नहीं',
            'लॉगिन उपलब्ध नाही',
          ),
        );
    }
  }

  Future<void> confirm() async {
    if (rows.text.trim().isNotEmpty) {
      final ok = await showDialog<bool>(
        context: context,
        builder: (c) => AlertDialog(
          title: Text(
            t(
              'Replace saved demo history?',
              'पुराना डेमो इतिहास बदलें?',
              'जुना डेमो इतिहास बदलायचा?',
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(c, false),
              child: Text(MaterialLocalizations.of(c).cancelButtonLabel),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(c, true),
              child: Text(t('Replace', 'बदलें', 'बदला')),
            ),
          ],
        ),
      );
      if (!mounted || ok != true) return;
    }
    await load(save: true);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: SafarTitle(
        7,
        t('Demo profile', 'डेमो प्रोफ़ाइल', 'डेमो प्रोफाइल'),
      ),
      actions: [
        IconButton(
          onPressed: busy ? null : () => load(),
          icon: const Icon(Icons.refresh),
        ),
      ],
    ),
    body: Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 650),
        child: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            Text(
              t(
                'Fictional details only. Name and occupation appear in new drafts. Earnings stay on this backend.',
                'केवल काल्पनिक जानकारी दें। नाम और काम नए मसौदे में दिखेंगे। कमाई सर्वर पर रहेगी।',
                'फक्त काल्पनिक माहिती. नवीन मसुद्यात नाव आणि काम दिसेल. उत्पन्न सर्व्हरवर राहील.',
              ),
            ),
            if (busy) const LinearProgressIndicator(),
            if (message.isNotEmpty) Text(message),
            if (profile == null && !busy && message.isNotEmpty)
              TextButton(
                onPressed: newDemo,
                child: Text(
                  t(
                    'Start separate demo',
                    'नया डेमो शुरू करें',
                    'नवीन डेमो सुरू करा',
                  ),
                ),
              ),
            if (profile != null) ...[
              TextField(
                controller: name,
                enabled: !busy,
                decoration: InputDecoration(labelText: t('Name', 'नाम', 'नाव')),
              ),
              TextField(
                controller: work,
                enabled: !busy,
                decoration: InputDecoration(
                  labelText: t('Occupation', 'काम', 'व्यवसाय'),
                ),
              ),
              const SizedBox(height: 20),
              Text(
                t(
                  'Optional daily history in ₹. Use one completed IST day per line. Leave blank to keep saved data. Include zero days. Use 30 days for estimates or 90 for expense averages.',
                  'वैकल्पिक दैनिक जानकारी ₹ में। एक पंक्ति प्रति पूरा दिन। खाली छोड़ने पर पुराना डेटा रहेगा। शून्य दिन भी जोड़ें। अनुमान के लिए 30 और औसत खर्च के लिए 90 दिन।',
                  'ऐच्छिक दैनिक माहिती ₹ मध्ये. प्रत्येक पूर्ण दिवसासाठी एक ओळ. रिकामे ठेवल्यास जुनी माहिती राहील. शून्य दिवस जोडा. अंदाजासाठी 30 व सरासरी खर्चासाठी 90 दिवस.',
                ),
              ),
              TextField(
                controller: rows,
                enabled: !busy,
                minLines: 3,
                maxLines: 8,
                decoration: InputDecoration(
                  labelText: t(
                    'Date, income, expenses',
                    'तारीख, आय, खर्च',
                    'तारीख, उत्पन्न, खर्च',
                  ),
                  hintText: 'YYYY-MM-DD,850,420',
                ),
              ),
              FilledButton(
                onPressed: busy ? null : confirm,
                child: Text(
                  t(
                    'Confirm and save',
                    'पुष्टि करें और सहेजें',
                    'पुष्टी करा व जतन करा',
                  ),
                ),
              ),
              if (profile!['revision'] == 0)
                TextButton(
                  onPressed: busy ? null : () => load(sample: true),
                  child: Text(
                    t(
                      'Use synthetic demo profile',
                      'डेमो उदाहरण लें',
                      'डेमो उदाहरण घ्या',
                    ),
                  ),
                ),
            ],
          ],
        ),
      ),
    ),
  );
}
