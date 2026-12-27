import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../shared/translations.dart';
import '../../shared/widgets/safar_controls.dart';
import '../../app/dashboard_shell.dart';
import '../../l10n/app_localizations.dart';

class SurakshaShellScreen extends StatelessWidget {
  const SurakshaShellScreen({super.key});
  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final theme = Theme.of(context);
    final c = theme.colorScheme;
    String t(String en, String hi, String mr) => tr(context, en, hi, mr);
    return Scaffold(
      appBar: AppBar(title: SafarTitle(5, l.navSuraksha)),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(18, 8, 18, 32),
        children: [
          Material(
            color: c.brightness == Brightness.dark
                ? const Color(0xff49312c)
                : const Color(0xffffe7c1),
            borderRadius: BorderRadius.circular(22),
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: Semantics(
                          header: true,
                          child: Text(
                            l.emergencyBannerTitle,
                            style: theme.textTheme.headlineSmall,
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      const SafarSpot(8, 74),
                    ],
                  ),
                  const SizedBox(height: 6),
                  Text(
                    l.emergencyBannerSubtitle,
                    style: theme.textTheme.bodyLarge,
                  ),
                  const SizedBox(height: 16),
                  SafarAction(
                    l.emergencyAction,
                    () => context.push('/emergency'),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 26),
          SafarSection(
            t('How can we help?', 'कैसी मदद चाहिए?', 'कशी मदत करू?'),
          ),
          const SizedBox(height: 10),
          Card(
            child: Column(
              children: [
                SafarRow(
                  t('Check a message', 'संदेश जाँचें', 'संदेश तपासा'),
                  leading: art('check', 50),
                  subtitle: t(
                    'Look for warning signs in a text or payment request.',
                    'संदेश या पैसे की माँग में खतरे के संकेत देखें।',
                    'संदेश किंवा पेमेंट विनंतीमधील धोक्याची चिन्हे पाहा.',
                  ),
                  onTap: () => context.push('/suraksha/checker'),
                ),
                const Divider(indent: 76, endIndent: 18, height: 1),
                SafarRow(
                  t('Report an issue', 'शिकायत करें', 'तक्रार करा'),
                  leading: art('report', 50),
                  subtitle: t(
                    'Prepare a demo complaint for review.',
                    'जाँच के लिए डेमो शिकायत तैयार करें।',
                    'तपासणीसाठी डेमो तक्रार तयार करा.',
                  ),
                  onTap: () => context.push('/suraksha/complaint'),
                ),
                const Divider(indent: 76, endIndent: 18, height: 1),
                SafarRow(
                  t('Support tickets', 'मेरी शिकायतें', 'माझ्या तक्रारी'),
                  leading: art('claim', 50),
                  subtitle: t(
                    'Review drafts and follow replies.',
                    'मसौदे और जवाब देखें।',
                    'मसुदे आणि उत्तरे पाहा.',
                  ),
                  onTap: () => context.push('/tickets'),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
