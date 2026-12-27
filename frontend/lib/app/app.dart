import '../shared/push.dart';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:saathi/app/router.dart';
import 'package:saathi/core/storage/local_prefs.dart';

import 'dashboard_shell.dart';

import 'package:saathi/l10n/app_localizations.dart';

class SaathiApp extends ConsumerWidget {
  const SaathiApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final router = ref.watch(routerProvider);
    final language = ref.watch(languageProvider);
    final push = PushService.instance;
    push.open = () => router.go('/history');
    push.refresh = () => ref.read(refreshHome.notifier).state++;
    push.start(language.code);
    ref.listen(languageProvider, (_, next) => push.languageChanged(next.code));

    return MaterialApp.router(
      scaffoldMessengerKey: pushMessenger,
      onGenerateTitle: (context) => AppLocalizations.of(context).appTitle,
      debugShowCheckedModeBanner: false,
      theme: saathiTheme(false, locale: language.locale),
      darkTheme: saathiTheme(true, locale: language.locale),
      themeMode: ref.watch(nightMode) ? ThemeMode.dark : ThemeMode.light,
      locale: language.locale,
      supportedLocales: const [Locale('en'), Locale('hi'), Locale('mr')],
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      routerConfig: router,
    );
  }
}
