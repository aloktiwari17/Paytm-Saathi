import '../core/theme/safar_art.dart';
export '../core/theme/safar_theme.dart';
export '../core/theme/safar_art.dart';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../core/storage/local_prefs.dart';
import '../core/theme/app_typography.dart';

const ink = Color(0xff102f31);
final nightMode = StateProvider<bool>(
  (ref) => ref.read(localPrefsProvider).getThemeMode() == 'dark',
);
// Session-only preference also survives returning via a new Home route.
final amountsHidden = StateProvider<bool>((ref) => false);
final caseActivity = StateProvider<String>((ref) => "");
final refreshHome = StateProvider<int>((ref) => 0);
typedef Copy = String Function(String);
Copy words(SaathiLanguage l) => (String s) {
  final parts = s.split('|');
  final index = switch (l) {
    SaathiLanguage.english => 0,
    SaathiLanguage.hindi => 1,
    SaathiLanguage.marathi => 2,
    SaathiLanguage.hinglish => 3,
  };
  return parts.length > index ? parts[index] : parts.first;
};
Widget art(String id, double size) => id == 'mark'
    ? SafarLogo(size, symbol: true)
    : SafarSpot(switch (id) {
        'loan' => 3,
        'claim' => 4,
        'check' => 5,
        'report' => 8,
        'avatar' => 7,
        _ => 6,
      }, size);
const ask = 'Ask Saathi|साथी से पूछें|साथीला विचारा|Saathi se poochho';
const pages = ['/home', '/loan', '/insurance', '/suraksha', '/history'];
const titles = [
  'Home|होम|मुख्यपृष्ठ|Home',
  'Loans|लोन|कर्ज|Loan',
  'Insurance|बीमा|विमा|Bima',
  'Fraud help|धोखाधड़ी में मदद|फसवणूक मदत|Fraud help',
  'My cases|मेरे मामले|माझी प्रकरणे|Mere cases',
];
const activeIcons = [
  Icons.home_rounded,
  Icons.account_balance_rounded,
  Icons.health_and_safety_rounded,
  Icons.gpp_maybe_rounded,
  Icons.folder_copy_rounded,
];
const icons = [
  Icons.home_outlined,
  Icons.account_balance_outlined,
  Icons.health_and_safety_outlined,
  Icons.gpp_maybe_outlined,
  Icons.folder_copy_outlined,
];

class DashboardShell extends ConsumerStatefulWidget {
  const DashboardShell({super.key, required this.path, required this.child});
  final String path;
  final Widget child;
  @override
  ConsumerState<DashboardShell> createState() => _Shell();
}

class _Shell extends ConsumerState<DashboardShell> {
  String seen = "";
  @override
  void didUpdateWidget(DashboardShell old) {
    super.didUpdateWidget(old);
    if (widget.path == '/home' && old.path != '/home') {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) ref.read(refreshHome.notifier).state++;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final language = ref.watch(languageProvider), t = words(language);
    final scheme = Theme.of(context).colorScheme;
    final w = MediaQuery.sizeOf(context).width;
    final wide = w >= 960 && MediaQuery.textScalerOf(context).scale(16) <= 19;
    final home = widget.path == '/home';
    final active =
        widget.path.startsWith('/tickets') || widget.path == '/emergency'
        ? 3
        : widget.path.startsWith('/cases')
        ? 4
        : pages.indexWhere((p) => widget.path.startsWith(p));
    void jump(String p) {
      if (widget.path != p) {
        if (p == '/home') {
          context.go(p);
        } else {
          context.push(p);
        }
      }
    }

    final nav = Row(
      mainAxisAlignment: MainAxisAlignment.spaceEvenly,
      children: [
        for (int i = 0; i < pages.length; i++)
          Expanded(
            child: Semantics(
              selected: i == active,
              button: true,
              label: t(titles[i]),
              excludeSemantics: true,
              onTap: () => jump(pages[i]),
              child: InkWell(
                borderRadius: BorderRadius.circular(22),
                onTap: () => jump(pages[i]),
                child: AnimatedContainer(
                  duration: MediaQuery.disableAnimationsOf(context)
                      ? Duration.zero
                      : const Duration(milliseconds: 180),
                  height: wide ? 48 : 64,
                  decoration: BoxDecoration(
                    color: active == i && wide
                        ? scheme.surfaceContainerHigh
                        : Colors.transparent,
                    borderRadius: BorderRadius.circular(24),
                  ),
                  alignment: Alignment.center,
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      if (!wide)
                        Icon(
                          active == i ? activeIcons[i] : icons[i],
                          size: 23,
                          color: active == i
                              ? scheme.tertiary
                              : scheme.onSurfaceVariant,
                        ),
                      Padding(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 3,
                          vertical: 2,
                        ),
                        child: FittedBox(
                          fit: BoxFit.scaleDown,
                          child: Text(
                            t(
                              i == 3 && !wide
                                  ? 'Fraud|मदद|मदत|Fraud'
                                  : titles[i],
                            ),
                            style: TextStyle(
                              fontSize: wide ? 15 : 12,
                              fontWeight: language.locale.weight(
                                active == i ? FontWeight.w800 : FontWeight.w600,
                              ),
                              color: active == i
                                  ? scheme.tertiary
                                  : scheme.onSurfaceVariant,
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
      ],
    );
    Widget menuIcon(IconData icon, String label) => Row(
      children: [
        Icon(icon, size: 20, color: scheme.primary),
        const SizedBox(width: 12),
        Expanded(child: Text(label)),
      ],
    );
    final controls = <Widget>[
      if (widget.path != '/speak')
        if ((wide ||
                (w >= 390 &&
                    (language == SaathiLanguage.english || w >= 455))) &&
            MediaQuery.textScalerOf(context).scale(16) <= 19)
          FilledButton.icon(
            onPressed: () => jump('/speak'),
            icon: Icon(
              Icons.graphic_eq_rounded,
              color: scheme.brightness == Brightness.dark
                  ? scheme.onPrimary
                  : const Color(0xffffb328),
            ),
            label: Text(t(ask)),
            style: FilledButton.styleFrom(
              padding: EdgeInsets.symmetric(horizontal: w < 540 ? 10 : 16),
              textStyle: Theme.of(context).textTheme.labelLarge
                  ?.copyWith(fontSize: w < 540 ? 13 : 15),
            ),
          )
        else
          IconButton.filled(
            tooltip: t(ask),
            onPressed: () => jump('/speak'),
            icon: Icon(Icons.graphic_eq_rounded, color: scheme.onPrimary),
          ),
      if (w > 640) const SizedBox(width: 14),
      PopupMenuButton<SaathiLanguage>(
        tooltip: t('Language|भाषा|भाषा|Language'),
        initialValue: language,
        onSelected: (v) => ref.read(languageProvider.notifier).setLanguage(v),
        itemBuilder: (_) => [
          for (final l in SaathiLanguage.values)
            PopupMenuItem(
              value: l,
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      l.nativeLabel,
                      style: TextStyle(fontFamily: l.locale.uiFont),
                    ),
                  ),
                  if (l == language)
                    Icon(Icons.check_rounded, color: scheme.primary),
                ],
              ),
            ),
        ],
        child: ConstrainedBox(
          constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Icon(Icons.language, size: 20),
              if (w > 640 &&
                  (!wide || w > 1150) &&
                  MediaQuery.textScalerOf(context).scale(16) < 22) ...[
                const SizedBox(width: 5),
                Text(
                  language == SaathiLanguage.hinglish
                      ? language.label
                      : language.nativeLabel,
                ),
                const Icon(Icons.expand_more, size: 16),
              ],
            ],
          ),
        ),
      ),
      if (w > 350)
        IconButton(
          tooltip: t(titles[4]),
          icon: Badge(
            isLabelVisible:
                ref.watch(caseActivity).isNotEmpty &&
                ref.watch(caseActivity) != seen,
            child: const Icon(Icons.notifications_none),
          ),
          onPressed: () {
            setState(() => seen = ref.read(caseActivity));
            jump('/history');
          },
        ),
      PopupMenuButton<String>(
        tooltip: t('Profile|प्रोफ़ाइल|प्रोफाइल|Profile'),
        onSelected: (v) {
          if (v == 'theme') {
            final on = !ref.read(nightMode);
            ref.read(nightMode.notifier).state = on;
            ref.read(localPrefsProvider).setThemeMode(on ? 'dark' : 'light');
          } else {
            jump(v);
          }
        },
        itemBuilder: (_) => [
          PopupMenuItem(
            value: '/profile',
            child: menuIcon(
              Icons.person_outline,
              t('Profile|प्रोफ़ाइल|प्रोफाइल|Profile'),
            ),
          ),
          PopupMenuItem(
            value: 'theme',
            child: menuIcon(
              ref.read(nightMode)
                  ? Icons.light_mode_outlined
                  : Icons.dark_mode_outlined,
              t(
                ref.read(nightMode)
                    ? 'Light mode|हल्का रंग|हलका रंग|Light mode'
                    : 'Dark mode|गहरा रंग|गडद रंग|Dark mode',
              ),
            ),
          ),
          PopupMenuItem(
            value: '/settings',
            child: menuIcon(
              Icons.settings_outlined,
              t('Settings|सेटिंग|सेटिंग|Settings'),
            ),
          ),
          PopupMenuItem(
            value: '/emergency',
            child: menuIcon(
              Icons.emergency_outlined,
              t('Emergency help|तुरंत मदद|तातडीची मदत|Emergency help'),
            ),
          ),
        ],
        child: SizedBox.square(
          dimension: 48,
          child: Center(
            child: DecoratedBox(
              decoration: BoxDecoration(
                color: scheme.surfaceContainerHigh,
                shape: BoxShape.circle,
              ),
              child: art('avatar', wide ? 44 : 39),
            ),
          ),
        ),
      ),
    ];
    return Scaffold(
      body: SafeArea(
        bottom: false,
        child: Column(
          children: [
            Material(
              color: scheme.surface,
              child: Center(
                child: Container(
                  height: wide ? 78 : 62,
                  constraints: const BoxConstraints(maxWidth: 1240),
                  padding: EdgeInsets.symmetric(horizontal: wide ? 24 : 12),
                  child: Row(
                    children: [
                      Expanded(
                        flex: 3,
                        child: Padding(
                          padding: const EdgeInsets.only(right: 10),
                          child: InkWell(
                            onTap: () => jump('/home'),
                            borderRadius: BorderRadius.circular(16),
                            child: SizedBox(
                              height: 48,
                              child: FittedBox(
                                fit: BoxFit.scaleDown,
                                alignment: Alignment.centerLeft,
                                child: SafarLogo(
                                  wide
                                      ? 162
                                      : w < 430
                                      ? 108
                                      : 119,
                                ),
                              ),
                            ),
                          ),
                        ),
                      ),
                      if (wide) ...[
                        const SizedBox(width: 34),
                        Expanded(flex: 8, child: nav),
                        const SizedBox(width: 30),
                      ],
                      ...controls,
                    ],
                  ),
                ),
              ),
            ),

            Expanded(
              child: Center(
                child: ConstrainedBox(
                  constraints: BoxConstraints(
                    maxWidth: home ? double.infinity : 900,
                  ),
                  child: widget.child,
                ),
              ),
            ),
          ],
        ),
      ),
      bottomNavigationBar: wide
          ? null
          : Material(
              color: scheme.surfaceContainerLow,
              child: SafeArea(
                top: false,
                child: SizedBox(height: 68, child: nav),
              ),
            ),
    );
  }
}
