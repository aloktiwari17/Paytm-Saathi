import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:saathi/app/router.dart';
import 'package:saathi/core/storage/local_prefs.dart';
import 'package:saathi/core/theme/app_theme.dart';
import 'package:saathi/l10n/app_localizations.dart';
import 'package:saathi/shared/widgets/responsive_mobile_frame.dart';

class SaathiApp extends ConsumerWidget {
  const SaathiApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final router = ref.watch(routerProvider);
    final language = ref.watch(languageProvider);

    return MaterialApp.router(
      title: 'Saathi',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.lightTheme,
      locale: language.locale,
      supportedLocales: const [Locale('en'), Locale('hi'), Locale('mr')],
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      routerConfig: router,
      builder: (context, child) {
        if (child == null) return const SizedBox.shrink();
        return ResponsiveMobileFrame(child: child);
      },
    );
  }
}
