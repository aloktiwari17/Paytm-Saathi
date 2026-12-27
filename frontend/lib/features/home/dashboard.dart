import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';

import '../../app/dashboard_shell.dart';
import '../../core/theme/app_typography.dart';
import '../../core/storage/local_prefs.dart';
import '../../shared/voice_api.dart';
import '../../shared/service_read.dart';
import '../cases/saved_cases.dart';
import 'cash_flow.dart';
import 'planner.dart';
import '../../shared/widgets/safar_controls.dart';

final dashboardReadProvider = serviceReadProvider;

/// The dashboard service stores only a count. Dates are a local illustration
/// from the as-of day up to, but excluding, the due day.
class WorkdayStrip extends StatelessWidget {
  const WorkdayStrip({
    super.key,
    required this.asOf,
    required this.due,
    required this.count,
    required this.selected,
    required this.t,
    required this.onChanged,
  });
  final DateTime asOf, due;
  final int count;
  final Set<int> selected;
  final Copy t;
  final ValueChanged<Set<int>> onChanged;
  @override
  Widget build(BuildContext context) {
    final locale = Localizations.localeOf(context);
    final c = Theme.of(context).colorScheme;
    final format = DateFormat.MMMEd(locale.languageCode);
    final intro = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          t(
            'Plan your workdays|काम के दिन चुनें|कामाचे दिवस निवडा|Kaam ke din chuno',
          ),
          style: Theme.of(context).textTheme.titleLarge,
        ),
        const SizedBox(height: 4),
        Text(
          t(
            'Tap a date for work or rest. Only the total is saved.|काम या छुट्टी के लिए तारीख़ चुनें। सिर्फ़ कुल दिन सहेजे जाते हैं।|काम किंवा सुटीसाठी तारीख निवडा. फक्त एकूण दिवस जतन होतात.|Kaam ya chhutti chuno. Sirf total save hoga.',
          ),
          style: TextStyle(color: c.onSurfaceVariant),
        ),
      ],
    );
    final dates = LayoutBuilder(
      builder: (context, box) {
        final scale = MediaQuery.textScalerOf(context).scale(14) / 14;
        final width =
            (box.maxWidth / (count + 1)).clamp(48.0, 112.0) *
            scale.clamp(1.0, 2.5);
        return SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: Row(
            children: [
              for (int i = 0; i <= count; i++)
                Builder(
                  builder: (_) {
                    final end = i == count, on = selected.contains(i);
                    final date = end
                        ? due
                        : DateTime(asOf.year, asOf.month, asOf.day + i);
                    final label = end
                        ? t('EMI|किस्त|हप्ता|EMI')
                        : on
                        ? t('Work|काम|काम|Kaam')
                        : t('Rest|छुट्टी|सुटी|Chhutti');
                    void toggle() {
                      final next = {...selected};
                      if (!next.add(i)) next.remove(i);
                      onChanged(next);
                    }

                    return Semantics(
                      label:
                          '${locale.displayDigits(format.format(date))}, $label',
                      button: !end,
                      toggled: end ? null : on,
                      onTap: end ? null : toggle,
                      child: ExcludeSemantics(
                        child: InkWell(
                          onTap: end ? null : toggle,
                          borderRadius: BorderRadius.circular(14),
                          child: SizedBox(
                            width: width,
                            child: Padding(
                              padding: const EdgeInsets.symmetric(vertical: 14),
                              child: Column(
                                children: [
                                  Text(
                                    locale.displayDigits(
                                      DateFormat(
                                        width < 58 ? 'EEE\nd' : 'EEE d',
                                        locale.languageCode,
                                      ).format(date),
                                    ),
                                    style: Theme.of(context)
                                        .textTheme
                                        .labelMedium,
                                    textAlign: TextAlign.center,
                                  ),
                                  AnimatedSwitcher(
                                    duration:
                                        MediaQuery.disableAnimationsOf(context)
                                        ? Duration.zero
                                        : const Duration(milliseconds: 180),
                                    child: SafarSpot(
                                      end
                                          ? 2
                                          : on
                                          ? 0
                                          : 1,
                                      52,
                                      key: ValueKey(label),
                                    ),
                                  ),
                                  Text(
                                    label,
                                    style: TextStyle(
                                      color: end ? c.tertiary : c.primary,
                                      fontWeight: locale.weight(
                                        FontWeight.w700,
                                      ),
                                    ),
                                    textAlign: TextAlign.center,
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ),
                      ),
                    );
                  },
                ),
            ],
          ),
        );
      },
    );
    return LayoutBuilder(
      builder: (context, box) => box.maxWidth >= 670
          ? Row(
              children: [
                SizedBox(width: 235, child: intro),
                const SizedBox(width: 18),
                Expanded(child: dates),
              ],
            )
          : Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [intro, dates],
            ),
    );
  }
}

class Dashboard extends ConsumerStatefulWidget {
  const Dashboard({super.key});
  @override
  ConsumerState<Dashboard> createState() => _Dashboard();
}

class _Dashboard extends ConsumerState<Dashboard> {
  Set<int>? previewDays;
  bool hidden = false, offline = false, casesUnavailable = false;
  bool loading = false, initialized = false;
  void toggleVisibility() {
    setState(() => hidden = !hidden);
    ref.read(amountsHidden.notifier).state = hidden;
  }

  String? name;
  List<Map> cases = [];
  Map? snapshot;
  List<num> earnings = [], expenses = [];
  bool saved = false, saving = false;
  String source = '';
  static const fields = ['balance', 'workdays', 'income', 'cost', 'bills'];
  int revision = 0;
  List<int> plan = [0, 0, 0, 0, 0];
  final scroll = ScrollController();
  @override
  void initState() {
    super.initState();
    hidden = ref.read(amountsHidden);
    load();
  }

  @override
  void dispose() {
    scroll.dispose();
    super.dispose();
  }

  Future<void> load() async {
    final r = ++revision;
    if (initialized) {
      setState(() => loading = true);
    } else {
      loading = true;
    }
    Future<Map?> read(String path) async {
      try {
        return await ref.read(dashboardReadProvider)(path) as Map;
      } catch (_) {
        return null;
      }
    }

    final result = await Future.wait([read('/cases'), read('/me/dashboard')]);
    if (!mounted || r != revision) return;
    final data = result[1];
    final profile = data?['profile'] as Map?;
    final rows = (data?['days'] as List? ?? []).whereType<Map>();
    final stored = data?['plan'] as Map?;
    setState(() {
      name = profile?['revision'] == 0 ? null : profile?['name'] as String?;
      source = profile?['source']?.toString() ?? '';
      offline = data == null;
      initialized = true;
      loading = false;
      casesUnavailable = result[0] == null;
      cases = (result[0]?['items'] as List? ?? []).whereType<Map>().toList();
      snapshot = data?['snapshot'] as Map?;
      earnings = [for (final row in rows) (row['income_paise'] as num) / 100];
      expenses = [for (final row in rows) (row['expenses_paise'] as num) / 100];
      previewDays = null;
      saved = stored != null;
      plan = [for (final field in fields) stored?[field] as int? ?? 0];
    });
    if (!casesUnavailable)
      ref.read(caseActivity.notifier).state = cases
          .map((item) => '${item["route"]}@${item["updated_at"]}')
          .join(',');
  }

  Future<void> save(Map base, List<int> values, Copy t) async {
    setState(() => saving = true);
    try {
      await VoiceApi.call(
        '/me/dashboard/plan',
        method: 'PUT',
        body: {
          ...base,
          'confirmed': true,
          for (int i = 0; i < fields.length; i++) fields[i]: values[i],
        },
      );
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              t(
                'Plan saved · No payment made|योजना सहेजी गई · कोई भुगतान नहीं हुआ|योजना जतन केली · पैसे भरलेले नाहीत|Plan save hua · Payment nahi hua',
              ),
            ),
          ),
        );
      }
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              t(
                'Save unconfirmed. Refresh and review.|सहेजने की पुष्टि नहीं हुई। फिर जाँचें।|जतन केल्याची खात्री नाही. पुन्हा तपासा.|Save confirm nahi hua. Dobara dekho.',
              ),
            ),
          ),
        );
      }
    } finally {
      if (mounted) await load();
      if (mounted) setState(() => saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final script = Localizations.localeOf(context);
    ref.listen(refreshHome, (_, next) => load());
    final t = words(ref.watch(languageProvider));
    final c = Theme.of(context).colorScheme;
    final width = MediaQuery.sizeOf(context).width;
    final small = width < 760;
    final wide = width >= 960;
    final now = DateTime.now(), hour = now.hour;
    final lang = script.languageCode;
    final dateLocale = lang == 'en' ? 'en_IN' : lang;
    final user = name?.trim().split(' ').first;
    final greeting = t(
      hour < 5
          ? 'Welcome back|नमस्ते|नमस्कार|Namaste'
          : hour < 12
          ? 'Good morning|सुप्रभात|शुभ सकाळ|Good morning'
          : hour < 17
          ? 'Good afternoon|नमस्ते|नमस्कार|Namaste'
          : 'Good evening|शुभ संध्या|शुभ संध्याकाळ|Namaste',
    );
    final base = snapshot;
    final ready = base?['emi_paise'] != null;
    final emi = (base?['emi_paise'] as num? ?? 0) / 100;
    final asOf = DateTime.tryParse(base?['as_of'] ?? '') ?? now;
    final due = DateTime.tryParse(base?['due'] ?? '') ?? asOf;
    final count = due.difference(asOf).inDays.clamp(0, 365).toInt();
    final draftPlan = [...plan];
    if (previewDays != null) draftPlan[1] = previewDays!.length;
    final projected = estimate(draftPlan);
    final after = projected - emi;
    String show(num n) => hidden ? '••••' : moneyFor(script, n);
    void go(String route) => context.push(route);
    Future<void> edit() async {
      if (saving) return;
      if (!ready || base == null) {
        if (offline) {
          await load();
        } else {
          go("/loan");
        }
        return;
      }
      if (hidden) {
        final reveal = await showDialog<bool>(
          context: context,
          builder: (ctx) => AlertDialog(
            title: Text(
              t(
                'Show amounts to edit?|रकम दिखाकर बदलें?|रक्कम दाखवून बदलायची?|Edit ke liye rakam dikhaayein?',
              ),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(ctx, false),
                child: Text(MaterialLocalizations.of(ctx).cancelButtonLabel),
              ),
              FilledButton(
                onPressed: () => Navigator.pop(ctx, true),
                child: Text(
                  t('Show amounts|रकम दिखाएँ|रक्कम दाखवा|Rakam dikhao'),
                ),
              ),
            ],
          ),
        );
        if (!context.mounted || reveal != true) return;
        toggleVisibility();
      }
      final p = await showModalBottomSheet<List<int>>(
        context: context,
        isScrollControlled: true,
        useRootNavigator: true,
        useSafeArea: true,
        showDragHandle: true,
        builder: (_) => Planner(
          initial: draftPlan,
          earnings: earnings,
          expenses: expenses,
          asOf: asOf,
          emi: emi,
          due: due,
          t: t,
        ),
      );
      if (p != null && mounted) await save(base, p, t);
    }

    final result = after >= 0
        ? t('left after EMI|किस्त के बाद बचेंगे|हप्त्यानंतर उरतील|EMI ke baad')
        : t('short of EMI|कम पड़ेंगे|कमी पडतील|kam padenge');
    void showMaths() {
      final entries = [
        (t('Set aside today|आज बचाई रकम|आजची बचत|Aaj ki bachat'), draftPlan[0]),
        (
          t('Planned earnings|अनुमानित कमाई|अंदाजित कमाई|Andaazit kamaai'),
          draftPlan[1] * draftPlan[2],
        ),
        (
          t('Work costs|काम का खर्च|कामाचा खर्च|Kaam ka kharcha'),
          -draftPlan[1] * draftPlan[3],
        ),
        (t('Other expenses|अन्य खर्च|इतर खर्च|Aur kharche'), -draftPlan[4]),
        (t('Before EMI|किस्त से पहले|हप्त्यापूर्वी|EMI se pehle'), projected),
        ('EMI', -emi),
        (t('After EMI|किस्त के बाद|हप्त्यानंतर|EMI ke baad'), after),
      ];
      showModalBottomSheet<void>(
        context: context,
        showDragHandle: true,
        isScrollControlled: true,
        useRootNavigator: true,
        useSafeArea: true,
        builder: (ctx) => SafeArea(
          child: ListView(
            shrinkWrap: true,
            padding: const EdgeInsets.fromLTRB(22, 0, 22, 20),
            children: [
              SafarTitle(3, t('Estimate|अनुमान|अंदाज|Andaaza')),
              const SizedBox(height: 10),
              for (final (index, entry) in entries.indexed) ...[
                if (index == 4 || index == 6) const Divider(),
                SafarFigure(
                  entry.$1,
                  show(entry.$2),
                  emphasis: index == 4 || index == 6,
                  color: index == 6 ? (after < 0 ? c.error : c.primary) : null,
                ),
              ],
              const SizedBox(height: 16),
              SafarAction(
                t('Edit figures|रकम बदलें|रक्कम बदला|Rakam badlo'),
                () {
                  Navigator.pop(ctx);
                  edit();
                },
                icon: Icons.edit_outlined,
              ),
            ],
          ),
        ),
      );
    }

    final dateText = script.displayDigits(
      DateFormat.yMMMEd(dateLocale).format(now),
    );
    final isLoading = loading && !initialized;
    final dateLine = Wrap(
      spacing: 10,
      runSpacing: 5,
      crossAxisAlignment: WrapCrossAlignment.center,
      children: [
        SafarCaption(dateText),
        Text(
          '·  ${t("Demo|डेमो|डेमो|Demo")}',
          style: Theme.of(context).textTheme.labelMedium
              ?.copyWith(color: c.onSurfaceVariant),
        ),
      ],
    );
    final hello = user == null || user.isEmpty ? greeting : '$greeting, $user';
    final intro = Semantics(
      header: true,
      child: Text(
        hello,
        style: Theme.of(context).textTheme.headlineMedium
            ?.copyWith(fontSize: small ? 25 : 33, height: 1.18),
      ),
    );
    final heroCopy = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      mainAxisSize: MainAxisSize.min,
      children: [
        dateLine,
        const SizedBox(height: 7),
        intro,
        if (isLoading) ...[
          const SizedBox(height: 28),
          Text(
            t(
              'Getting your day ready…|आज की जानकारी ला रहे हैं…|आजची माहिती आणत आहोत…|Aaj ki jaankari aa rahi hai…',
            ),
          ),
          const SizedBox(height: 12),
          const SizedBox(width: 192, child: LinearProgressIndicator()),
          const SizedBox(height: 28),
        ] else if (!ready) ...[
          const SizedBox(height: 12),
          Text(
            t(
              offline
                  ? 'Your plan couldn’t load. You can still open the fraud help guide offline.|योजना लोड नहीं हुई। धोखाधड़ी की गाइड बिना इंटरनेट के भी देख सकते हैं।|योजना लोड झाली नाही. फसवणूक मदत मार्गदर्शक ऑफलाइनही उघडता येतो.|Plan load nahi hua. Fraud help guide offline bhi khulti hai.'
                  : 'Choose a demo loan to see your next EMI and plan your workdays.|अगली किस्त देखने और काम के दिन चुनने के लिए डेमो लोन चुनें।|पुढचा हप्ता पाहण्यासाठी आणि कामाचे दिवस ठरवण्यासाठी डेमो कर्ज निवडा.|Agli EMI aur kaam ke din plan karne ke liye demo loan chuno.',
            ),
            style: Theme.of(context).textTheme.bodyLarge,
          ),
          const SizedBox(height: 17),
          Wrap(
            spacing: 12,
            runSpacing: 4,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              SafarAction(
                t(
                  offline
                      ? 'Try again|फिर कोशिश करें|पुन्हा प्रयत्न करा|Phir try karo'
                      : 'Choose a loan|लोन चुनें|कर्ज निवडा|Loan chuno',
                ),
                edit,
                busy: loading,
                icon: offline
                    ? Icons.refresh_rounded
                    : Icons.arrow_forward_rounded,
              ),
              if (offline)
                TextButton.icon(
                  icon: const Icon(Icons.shield_outlined, size: 18),
                  onPressed: () => go('/emergency'),
                  label: Text(
                    t('Fraud guide|सुरक्षा गाइड|मदत मार्गदर्शक|Fraud guide'),
                  ),
                ),
            ],
          ),
          const SizedBox(height: 6),
        ] else ...[
          SizedBox(height: small ? 14 : 20),
          Wrap(
            spacing: 8,
            runSpacing: 2,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              Text(
                saved
                    ? t(
                        'Estimated before EMI|किस्त से पहले अनुमान|हप्त्यापूर्वीचा अंदाज|EMI se pehle ka andaaza',
                      )
                    : t('Next EMI|अगली किस्त|पुढचा हप्ता|Agli EMI'),
                style: Theme.of(context).textTheme.labelLarge,
              ),
              Text(
                '·  ${t("Due|देय|देय|Due")} ${script.displayDigits((due.year == now.year ? DateFormat.MMMd(dateLocale) : DateFormat.yMMMd(dateLocale)).format(due))}',
                style: Theme.of(context).textTheme.bodyMedium
                    ?.copyWith(color: c.onSurfaceVariant),
              ),
            ],
          ),
          Row(
            children: [
              Flexible(
                child: FittedBox(
                  fit: BoxFit.scaleDown,
                  child: Text(
                    show(saved ? projected : emi),
                    style: TextStyle(
                      fontWeight: script.weight(FontWeight.w800),
                      fontSize: small ? 50 : 68,
                      letterSpacing: script.tracking(-2),
                      height: 1.12,
                      fontFeatures: const [FontFeature.tabularFigures()],
                    ),
                  ),
                ),
              ),
              IconButton(
                tooltip: hidden
                    ? t('Show amounts|रकम दिखाएँ|रक्कम दाखवा|Rakam dikhao')
                    : t('Hide amounts|रकम छिपाएँ|रक्कम लपवा|Rakam chhupao'),
                onPressed: toggleVisibility,
                icon: Icon(
                  hidden
                      ? Icons.visibility_off_outlined
                      : Icons.visibility_outlined,
                ),
              ),
            ],
          ),
          if (saved && !hidden) ...[
            const SizedBox(height: 3),
            Semantics(
              liveRegion: true,
              child: Text(
                '${show(after.abs())} $result · ${show(emi)} EMI',
                style: TextStyle(
                  color: after < 0 ? c.error : c.primary,
                  fontWeight: script.weight(FontWeight.w700),
                ),
              ),
            ),
          ],
          Wrap(
            spacing: 14,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              if (saved && !hidden)
                TextButton.icon(
                  onPressed: showMaths,
                  iconAlignment: IconAlignment.end,
                  icon: const Icon(Icons.north_east_rounded, size: 18),
                  label: Text(
                    t('See the maths|हिसाब देखें|हिशेब पाहा|Hisaab dekho'),
                  ),
                  style: TextButton.styleFrom(padding: EdgeInsets.zero),
                )
              else if (!saved)
                Padding(
                  padding: const EdgeInsets.only(top: 12, bottom: 6),
                  child: SafarAction(
                    t('Plan my EMI|किस्त की योजना|हप्ता नियोजन|EMI plan'),
                    edit,
                    busy: saving,
                  ),
                ),
              if (previewDays != null)
                SafarCaption(t('Preview|अनुमान|झलक|Preview'), color: c.primary),
            ],
          ),
        ],
      ],
    );
    final stock = c.brightness == Brightness.dark
        ? c.surfaceContainer
        : const Color(0xffffe7c1);
    final payment = ClipRRect(
      borderRadius: BorderRadius.circular(20),
      child: ColoredBox(
        color: stock,
        child: LayoutBuilder(
          builder: (context, box) {
            final stacked =
                box.maxWidth < 670 ||
                MediaQuery.textScalerOf(context).scale(16) > 20;
            final street = Image.asset(
              'assets/saathi/road.png',
              color: c.brightness == Brightness.dark
                  ? const Color(0xffc5d8d2)
                  : null,
              colorBlendMode: BlendMode.modulate,
              fit: stacked ? BoxFit.cover : BoxFit.fitHeight,
              alignment: Alignment.centerRight,
              excludeFromSemantics: true,
            );
            if (stacked) {
              return Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Padding(
                    padding: const EdgeInsets.fromLTRB(20, 20, 20, 0),
                    child: heroCopy,
                  ),
                  AspectRatio(
                    aspectRatio: 2.38,
                    child: Stack(
                      fit: StackFit.expand,
                      children: [
                        street,
                        DecoratedBox(
                          decoration: BoxDecoration(
                            gradient: LinearGradient(
                              begin: Alignment.topCenter,
                              end: Alignment.bottomCenter,
                              colors: [stock, stock.withValues(alpha: 0)],
                              stops: const [0, .18],
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              );
            }
            return Stack(
              children: [
                Positioned.fill(child: street),
                Positioned.fill(
                  child: DecoratedBox(
                    decoration: BoxDecoration(
                      gradient: LinearGradient(
                        colors: [stock, stock, stock.withValues(alpha: 0)],
                        stops: const [0, .32, .59],
                      ),
                    ),
                  ),
                ),
                Padding(
                  padding: EdgeInsets.symmetric(
                    horizontal: box.maxWidth < 850 ? 24 : 34,
                    vertical: 26,
                  ),
                  child: SizedBox(width: box.maxWidth * .42, child: heroCopy),
                ),
              ],
            );
          },
        ),
      ),
    );
    final strip =
        ready && saved && count > 0 && plan[1] >= 0 && plan[1] <= count
        ? WorkdayStrip(
            asOf: asOf,
            due: due,
            count: count,
            selected:
                previewDays ?? Set<int>.of(List.generate(plan[1], (i) => i)),
            t: t,
            onChanged: (days) => setState(() => previewDays = days),
          )
        : null;
    final planActions = Wrap(
      crossAxisAlignment: WrapCrossAlignment.center,
      spacing: 12,
      runSpacing: 6,
      children: [
        if (ready && saved)
          Text(
            '${script.displayDigits(draftPlan[1].toString())} ${t("workdays|काम के दिन|कामाचे दिवस|din kaam")}',
            style: Theme.of(context).textTheme.titleMedium,
          ),
        if (previewDays != null)
          IconButton(
            tooltip: t('Undo|पूर्ववत|पूर्ववत|Undo'),
            onPressed: () => setState(() => previewDays = null),
            icon: const Icon(Icons.undo),
          ),
        SafarAction(
          t(
            previewDays == null
                ? 'Plan my EMI|किस्त की योजना|हप्ता नियोजन|EMI plan'
                : 'Review plan|योजना जाँचें|योजना तपासा|Plan dekho',
          ),
          edit,
          busy: saving,
        ),
      ],
    );
    final workdays = strip == null
        ? planActions
        : width >= 1024 && MediaQuery.textScalerOf(context).scale(16) < 20
        ? Row(
            children: [
              Expanded(child: strip),
              const SizedBox(width: 32),
              SizedBox(width: 212, child: planActions),
            ],
          )
        : Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [strip, planActions],
          );
    final draft = cases
        .where(
          (e) =>
              ['claim', 'session'].contains(e['kind']) &&
              ['draft', 'ask_user', 'manual_edit'].contains(e['state']),
        )
        .firstOrNull;
    final actions = [
      (
        'loan',
        t('Explain loan|लोन समझें|कर्ज समजून घ्या|Loan samjho'),
        '/loan',
      ),
      (
        'claim',
        t(
          draft == null
              ? 'File a claim|दावा करें|दावा करा|Claim karo'
              : 'Resume claim|दावा पूरा करें|दावा पूर्ण करा|Claim poora karo',
        ),
        draft?['route']?.toString() ?? '/insurance',
      ),
      (
        'check',
        t('Check a message|संदेश जाँचें|संदेश तपासा|Message dekho'),
        '/suraksha/checker',
      ),
      (
        'report',
        t('Report fraud|शिकायत करें|तक्रार करा|Fraud report karo'),
        '/suraksha/complaint',
      ),
    ];
    final tiles = LayoutBuilder(
      builder: (context, box) {
        final scale = MediaQuery.textScalerOf(context).scale(16) / 16;
        final columns = box.maxWidth >= 900 * scale
            ? 4
            : box.maxWidth >= 304 * scale
            ? 2
            : 1;
        final spacing = small ? 10.0 : 14.0;
        final itemWidth = (box.maxWidth - spacing * (columns - 1)) / columns;
        final compact = itemWidth < 210;
        final colors = [
          const Color(0xffe3eee4),
          const Color(0xffffebce),
          const Color(0xfff8e3d8),
          const Color(0xffe3ecee),
        ];
        final darkColors = [
          const Color(0xff1c3e38),
          const Color(0xff443927),
          const Color(0xff49312c),
          const Color(0xff233c44),
        ];
        Widget service(int i) {
          final (image, label, path) = actions[i];
          return SizedBox(
            width: itemWidth,
            child: Material(
              color: c.brightness == Brightness.dark
                  ? darkColors[i]
                  : colors[i],
              borderRadius: BorderRadius.circular(18),
              child: InkWell(
                onTap: () => go(path),
                borderRadius: BorderRadius.circular(18),
                child: Padding(
                  padding: EdgeInsets.symmetric(
                    vertical: compact ? 10 : 16,
                    horizontal: compact ? 10 : 14,
                  ),
                  child: Row(
                    children: [
                      art(image, compact ? 40 : 56),
                      SizedBox(width: compact ? 7 : 12),
                      Expanded(
                        child: Text(
                          label,
                          style: Theme.of(context).textTheme.titleMedium
                              ?.copyWith(
                                fontSize: compact ? 14 : 16,
                                height: 1.25,
                              ),
                        ),
                      ),
                      if (!compact) ...[
                        const SizedBox(width: 6),
                        Icon(
                          Icons.arrow_outward_rounded,
                          size: 18,
                          color: c.primary,
                        ),
                      ],
                    ],
                  ),
                ),
              ),
            ),
          );
        }

        return Column(
          children: [
            for (int first = 0; first < actions.length; first += columns) ...[
              if (first > 0) SizedBox(height: spacing),
              IntrinsicHeight(
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    for (int i = first; i < first + columns; i++) ...[
                      if (i != first) SizedBox(width: spacing),
                      service(i),
                    ],
                  ],
                ),
              ),
            ],
          ],
        );
      },
    );
    final graphPanel = earnings.length < 7
        ? SafarPrompt(
            spot: 3,
            title: t('Cash flow|पैसों का हिसाब|पैशांचा हिशेब|Paise ka hisaab'),
            detail: t(
              'Add 7 days of earnings and expenses to compare them here.|कमाई और खर्च की तुलना के लिए ७ दिनों का हिसाब जोड़ें।|तुलनेसाठी ७ दिवसांची कमाई व खर्च जोडा.|7 din ki kamaai aur kharche jodo.',
            ),
            action: t('Add my figures|रकम जोड़ें|रक्कम जोडा|Hisaab jodo'),
            onPressed: () => go('/profile/income'),
          )
        : SizedBox(
            height:
                (small ? 350.0 : 370.0) +
                MediaQuery.textScalerOf(context).scale(185) -
                185,
            child: CashFlow(
              t,
              hidden,
              toggleVisibility,
              key: ValueKey(earnings.length),
              earnings: earnings,
              expenses: expenses,
              asOf: asOf,
            ),
          );
    final recentPanel = Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SafarSection(
          t('Recent activity|हाल की गतिविधि|अलीकडील हालचाली|Recent activity'),
          action: TextButton(
            onPressed: () => go('/history'),
            child: Text(t('View all →|सभी देखें →|सर्व पहा →|Sab dekho →')),
          ),
        ),
        const SizedBox(height: 6),
        if (casesUnavailable && cases.isEmpty)
          SafarNotice(
            t(
              'Cases couldn’t load.|मामले लोड नहीं हुए।|प्रकरणे लोड झाली नाहीत.|Cases load nahi hue.',
            ),
            icon: Icons.cloud_off_rounded,
            action: t('Retry|फिर कोशिश करें|पुन्हा प्रयत्न करा|Retry'),
            onPressed: loading ? null : load,
          )
        else if (cases.isEmpty)
          SafarPrompt(
            spot: 4,
            title: t(
              'No saved cases yet|अभी कोई मामला नहीं|अजून प्रकरणे नाहीत|Abhi koi case nahi',
            ),
            detail: t(
              'Find your loan sessions, claims and support tickets here.|यहाँ लोन, दावे और शिकायतें दिखेंगी।|इथे कर्ज, दावे आणि तक्रारी दिसतील.|Yahan loan, claims aur tickets dikhenge.',
            ),
          )
        else
          Card(
            margin: EdgeInsets.zero,
            child: Column(
              children: [
                if (casesUnavailable)
                  SafarNotice(
                    t(
                      'Showing earlier activity. Pull to refresh.|पुरानी गतिविधि दिख रही है। फिर लोड करें।|आधीची माहिती दिसत आहे. पुन्हा तपासा.|Purani activity hai. Refresh karo.',
                    ),
                  ),
                for (final item in cases.take(3))
                  CaseRow(item, onTap: () => go(item['route']), compact: true),
              ],
            ),
          ),
      ],
    );
    return RefreshIndicator(
      onRefresh: load,
      child: ListView(
        controller: scroll,
        physics: const AlwaysScrollableScrollPhysics(),
        children: [
          Center(
            child: Container(
              constraints: const BoxConstraints(maxWidth: 1240),
              padding: EdgeInsets.symmetric(
                horizontal: small ? 16 : 24,
                vertical: small ? 8 : 16,
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  payment,
                  if (ready && saved) ...[const SizedBox(height: 20), workdays],
                  const SizedBox(height: 24),
                  SafarSection(
                    t('Quick actions|ज़रूरी काम|महत्त्वाची कामे|Zaroori kaam'),
                  ),
                  const SizedBox(height: 12),
                  tiles,
                  if (!isLoading) ...[
                    const SizedBox(height: 24),
                    if (offline && casesUnavailable)
                      SafarRow(
                        t(
                          'Emergency fraud help|तुरंत मदद|तातडीची मदत|Emergency fraud help',
                        ),
                        leading: const SafarSpot(5, 54),
                        subtitle: t(
                          '1930 · Offline guide|1930 · ऑफ़लाइन गाइड|1930 · ऑफलाइन मार्गदर्शक|1930 · Offline guide',
                        ),
                        onTap: () => go('/emergency'),
                      )
                    else if (offline)
                      recentPanel
                    else if (wide &&
                        MediaQuery.textScalerOf(context).scale(16) < 20)
                      Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Expanded(flex: 5, child: graphPanel),
                          const SizedBox(width: 32),
                          Expanded(flex: 4, child: recentPanel),
                        ],
                      )
                    else ...[
                      graphPanel,
                      const SizedBox(height: 20),
                      recentPanel,
                    ],
                  ],
                  const SizedBox(height: 18),
                  Text(
                    t(
                      source == 'synthetic_sample'
                          ? 'Sample cash flow · Simulated EMI|नमूना आय और खर्च · डेमो किस्त|नमुना उत्पन्न व खर्च · डेमो हप्ता|Sample cash flow · Demo EMI'
                          : 'EMI simulation · No payment|किस्त अनुमान · भुगतान नहीं|हप्त्याचा अंदाज · पैसे भरले नाहीत|EMI estimate · Payment nahi',
                    ),
                    textAlign: TextAlign.center,
                    style: TextStyle(color: c.onSurfaceVariant, fontSize: 12),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
