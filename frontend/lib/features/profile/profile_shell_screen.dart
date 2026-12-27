import 'package:saathi/core/theme/safar_art.dart';
import '../../shared/journey.dart';
import 'rider_context.dart';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';
import 'package:saathi/core/storage/local_db.dart';
import 'package:saathi/core/storage/local_prefs.dart';
import 'package:saathi/core/theme/app_colors.dart';
import 'package:saathi/core/theme/app_spacing.dart';
import 'package:saathi/features/home/home_provider.dart';
import 'package:saathi/l10n/app_localizations.dart';
import 'package:saathi/shared/widgets/saathi_button.dart';
import 'package:saathi/shared/widgets/saathi_card.dart';
import 'package:saathi/shared/widgets/status_badge.dart';

class ProfileShellScreen extends ConsumerWidget {
  const ProfileShellScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final selectedLang = ref.watch(languageProvider);
    final isWebMem = ref.watch(localDatabaseProvider).isInMemoryWebStore;

    return Scaffold(
      appBar: AppBar(
        title: SafarTitle(7, l10n.navProfile),
        actions: [
          IconButton(
            tooltip: tr(context, 'Settings', 'सेटिंग्स', 'सेटिंग्ज'),
            onPressed: () => context.push('/settings'),
            icon: const Icon(LucideIcons.settings, size: 20),
          ),
        ],
      ),
      body: ListView(
        padding: AppSpacing.screenPadding,
        children: [
          ListTile(
            leading:const Icon(Icons.person_outline),
            title:Text(tr(context,'My demo profile and income','मेरी डेमो प्रोफ़ाइल और आय','माझे डेमो प्रोफाइल व उत्पन्न')),
            trailing:const Icon(Icons.chevron_right),
            onTap:()=>Navigator.of(context).push(MaterialPageRoute(builder:(_)=>RiderContext(selectedLang.code))),
          ),
          SaathiCard(
            child: Row(
              children: [
                CircleAvatar(
                  radius: 26,
                  backgroundColor: AppColors.primaryNavy,
                  child: const Text(
                    'RK',
                    style: TextStyle(
                      color: Colors.white,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
                const SizedBox(width: AppSpacing.md),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        tr(context,'Example • Ramesh Kumar','उदाहरण • रमेश कुमार','उदाहरण • रमेश कुमार'),
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      Text(
                        tr(
                          context,
                          'Age 32 • Delivery partner • Mumbai',
                          '32 वर्ष • डिलीवरी पार्टनर • मुंबई',
                          'वय ३२ • डिलिव्हरी पार्टनर • मुंबई',
                        ),
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                    ],
                  ),
                ),
                StatusBadge(label: l10n.simulationLabel, tone: StatusTone.info),
              ],
            ),
          ),
          const SizedBox(height: AppSpacing.lg),
          Text(
            l10n.languageSetting,
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: AppSpacing.sm),
          SaathiCard(
            child: Column(
              children: SaathiLanguage.values.map((lang) {
                final active = lang == selectedLang;
                return ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: Icon(
                    active ? LucideIcons.circleCheck : LucideIcons.circle,
                    color: active
                        ? Theme.of(context).colorScheme.primary
                        : Theme.of(context).colorScheme.onSurfaceVariant,
                  ),
                  title: Text(lang.nativeLabel),
                  onTap: () =>
                      ref.read(languageProvider.notifier).setLanguage(lang),
                );
              }).toList(),
            ),
          ),
          const SizedBox(height: AppSpacing.lg),
          SaathiCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  tr(
                    context,
                    'Local storage',
                    'स्थानीय संग्रह',
                    'स्थानिक संचय',
                  ),
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                const SizedBox(height: AppSpacing.xs),
                Text(
                  isWebMem
                      ? tr(
                          context,
                          'Temporary browser cache',
                          'अस्थायी ब्राउज़र कैश',
                          'तात्पुरता ब्राउझर कॅश',
                        )
                      : tr(
                          context,
                          'Device storage',
                          'डिवाइस पर संग्रह',
                          'डिव्हाइसवर संग्रह',
                        ),
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ],
            ),
          ),
          const SizedBox(height: AppSpacing.lg),
          SaathiButton(
            label: l10n.resetDemoButton,
            icon: LucideIcons.rotateCcw,
            variant: SaathiButtonVariant.secondary,
            onPressed: () async {
              await ref.read(homeDashboardProvider.notifier).resetDemo();
              if (context.mounted) {
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(
                    content: Text(
                      tr(
                        context,
                        'Demo profile restored',
                        'डेमो प्रोफ़ाइल बहाल हुई',
                        'डेमो प्रोफाइल पूर्ववत केले',
                      ),
                    ),
                  ),
                );
              }
            },
          ),
        ],
      ),
    );
  }
}
