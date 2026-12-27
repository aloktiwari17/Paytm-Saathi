import 'package:saathi/core/theme/safar_art.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../shared/translations.dart';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../shared/service_read.dart';
import '../../shared/widgets/safar_controls.dart';
import '../../core/theme/app_typography.dart';

import 'package:intl/intl.dart';

String caseLabel(BuildContext c, String code) {
  String t(String en, String hi, String mr) => tr(c, en, hi, mr);
  return switch (code) {
    'ticket' => t('Support ticket', 'शिकायत', 'तक्रार'),
    'loan' => t('Loan session', 'लोन सत्र', 'कर्ज सत्र'),
    'session' => t('Insurance conversation', 'बीमा बातचीत', 'विमा संभाषण'),
    'claim' => t('Insurance claim', 'बीमा दावा', 'विमा दावा'),
    'draft' => t('Draft', 'मसौदा', 'मसुदा'),
    'review' => t('Review details', 'विवरण जाँचें', 'तपशील तपासा'),
    'pending_ack' => t('Awaiting receipt', 'पुष्टि बाकी', 'पोच बाकी'),
    'acknowledged' => t('Received', 'प्राप्त', 'प्राप्त'),
    'under_review' => t('Under review', 'जाँच जारी', 'तपासणी सुरू'),
    'needs_info' => t(
      'Documents requested',
      'दस्तावेज़ चाहिए',
      'कागदपत्रे हवीत',
    ),
    'escalated' => t('Escalated', 'वरिष्ठ टीम को भेजा', 'वरिष्ठांकडे पाठवले'),
    'resolution_proposed' => t('Review response', 'जवाब जाँचें', 'उत्तर तपासा'),
    'recall' => t('Recall due', 'समझ फिर जाँचें', 'समज पुन्हा तपासा'),
    'resolved' => t('Resolved', 'समाधान हुआ', 'निराकरण झाले'),
    'offer' => t('Offer', 'प्रस्ताव', 'ऑफर'),
    'explain' => t('Terms', 'शर्तें', 'अटी'),
    'scenario' => t('Calculation', 'गणना', 'गणना'),
    'assessed' ||
    'teach_back' => t('Understanding', 'समझ की जाँच', 'समज तपासणी'),
    'summary' => t('Summary', 'सारांश', 'सारांश'),
    'ask_user' ||
    'manual_edit' => t('More details needed', 'जानकारी बाकी', 'तपशील बाकी'),
    _ => code,
  };
}

String localTime(String iso) =>
    DateTime.parse(iso).toLocal().toString().substring(0, 16);

String caseTime(BuildContext context, String iso) {
  final locale = Localizations.localeOf(context);
  final date = DateTime.tryParse(iso)?.toLocal();
  if (date == null) return iso;
  return locale.displayDigits(
    DateFormat.yMMMd(locale.languageCode).add_jm().format(date),
  );
}

class CaseRow extends StatelessWidget {
  const CaseRow(
    this.item, {
    super.key,
    required this.onTap,
    this.compact = false,
  });
  final Map item;
  final VoidCallback? onTap;
  final bool compact;
  @override
  Widget build(BuildContext context) {
    final c = Theme.of(context).colorScheme;
    final state = item['state'] as String;
    final needsAction = const [
      'draft',
      'ask_user',
      'manual_edit',
      'review',
      'needs_info',
      'recall',
      'resolution_proposed',
    ].contains(state);
    return SafarRow(
      caseLabel(context, item['kind']),
      compact: compact,
      leading: SafarSpot(switch (item['kind']) {
        'loan' => 3,
        'ticket' => 8,
        _ => 4,
      }, compact ? 48 : 54),
      subtitle: [
        if (!compact && item['reference'] != null) item['reference'],
        caseTime(context, item['updated_at']),
      ].join(' · '),
      meta: Text(
        caseLabel(context, state),
        style: Theme.of(context).textTheme.labelLarge?.copyWith(
          fontSize: 14,
          color: needsAction ? c.tertiary : c.primary,
        ),
      ),
      onTap: onTap,
    );
  }
}

class SavedCases extends ConsumerStatefulWidget {
  const SavedCases({super.key});
  @override
  ConsumerState<SavedCases> createState() => _SavedCasesState();
}

class _SavedCasesState extends ConsumerState<SavedCases> {
  List items = [];
  String filter = 'all';
  bool matches(dynamic item, String value) =>
      value == 'all' ||
      item['kind'] == value ||
      (value == 'claim' && item['kind'] == 'session');
  String? verified;
  bool busy = false, failed = false;

  @override
  void initState() {
    super.initState();
    refresh();
  }

  Future<void> refresh() async {
    if (busy) return;
    setState(() => busy = true);
    try {
      final data = await ref.read(serviceReadProvider)('/cases');
      items = data['items'];
      verified = data['verified_at'];
      failed = false;
    } catch (_) {
      failed = true;
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    String t(String en, String hi, String mr) => tr(context, en, hi, mr);
    return Scaffold(
      appBar: AppBar(
        title: SafarTitle(
          7,
          t('Saved cases', 'सहेजे गए केस', 'जतन केलेली प्रकरणे'),
        ),
        actions: [
          IconButton(
            tooltip: t("Refresh", "फिर देखें", "पुन्हा तपासा"),
            onPressed: busy ? null : refresh,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 720),
          child: RefreshIndicator(
            onRefresh: refresh,
            child: ListView(
              physics: const AlwaysScrollableScrollPhysics(),
              padding: const EdgeInsets.all(20),
              children: [
                if (busy) const LinearProgressIndicator(),
                if (failed && items.isNotEmpty)
                  SafarNotice(
                    t(
                      'Could not refresh. Saved statuses may be outdated.',
                      'अपडेट नहीं हुआ। स्थिति पुरानी हो सकती है।',
                      'अपडेट झाले नाही. स्थिती जुनी असू शकते.',
                    ),
                    error: true,
                  ),
                if (verified != null)
                  Text(
                    '${t("Demo • Last verified", "डेमो • अंतिम जाँच", "डेमो • शेवटची तपासणी")} ${caseTime(context, verified!)}',
                  ),
                const SizedBox(height: 16),
                Wrap(
                  spacing: 8,
                  runSpacing: 6,
                  children: [
                    for (final key in ['all', 'loan', 'claim', 'ticket'])
                      ChoiceChip(
                        selected: filter == key,
                        showCheckmark: false,
                        label: Text(
                          '${key == "all" ? t("All", "सभी", "सर्व") : caseLabel(context, key)}  ${items.where((item) => matches(item, key)).length}',
                        ),
                        onSelected: (_) => setState(() => filter = key),
                      ),
                  ],
                ),
                const SizedBox(height: 12),
                if (!busy && items.isEmpty)
                  SafarPrompt(
                    spot: failed ? 8 : 4,
                    title: failed
                        ? t(
                            'Cases couldn’t load',
                            'मामले लोड नहीं हुए',
                            'प्रकरणे लोड झाली नाहीत',
                          )
                        : t(
                            'No saved cases yet',
                            'कोई केस नहीं',
                            'अजून प्रकरणे नाहीत',
                          ),
                    detail: failed
                        ? t(
                            'Check the connection and try again. Your saved status is unknown.',
                            'कनेक्शन जाँचें और फिर कोशिश करें। सहेजी स्थिति अभी नहीं दिख रही।',
                            'कनेक्शन तपासा आणि पुन्हा प्रयत्न करा. जतन केलेली स्थिती सध्या दिसत नाही.',
                          )
                        : t(
                            'Loan sessions, claims and support tickets will appear here.',
                            'लोन, दावे और शिकायतें यहाँ दिखेंगी।',
                            'कर्ज, दावे आणि तक्रारी इथे दिसतील.',
                          ),
                    action: failed
                        ? t('Try again', 'फिर कोशिश करें', 'पुन्हा प्रयत्न करा')
                        : t('Ask Saathi', 'साथी से पूछें', 'साथीला विचारा'),
                    onPressed: failed ? refresh : () => context.push('/speak'),
                    icon: failed ? Icons.refresh : Icons.arrow_forward,
                  )
                else if (!busy && !items.any((item) => matches(item, filter)))
                  SafarNotice(
                    t(
                      'No matching cases',
                      'ऐसा कोई मामला नहीं',
                      'असे प्रकरण नाही',
                    ),
                    action: t('Show all', 'सभी देखें', 'सर्व पहा'),
                    onPressed: () => setState(() => filter = 'all'),
                  ),
                for (final item in items.where((item) => matches(item, filter)))
                  Card(
                    child: CaseRow(
                      item,
                      onTap: () async {
                        await context.push(item['route']);
                        if (mounted) await refresh();
                      },
                    ),
                  ),
                const SizedBox(height: 18),
                OutlinedButton.icon(
                  onPressed: () => context.push('/tickets'),
                  icon: const Icon(Icons.receipt_long_outlined),
                  label: Text(
                    t('My support tickets', 'मेरी शिकायतें', 'माझ्या तक्रारी'),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
