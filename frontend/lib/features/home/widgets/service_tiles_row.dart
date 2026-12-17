import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';
import 'package:saathi/core/theme/app_colors.dart';
import 'package:saathi/core/theme/app_spacing.dart';
import 'package:saathi/l10n/app_localizations.dart';

/// Three visually distinct pastel service tiles inspired by Designs B and C.
class ServiceTilesRow extends StatelessWidget {
  const ServiceTilesRow({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final textScale = MediaQuery.textScalerOf(context).scale(1.0);

    final tiles = [
      _ServiceTileData(
        title: l10n.loanTileTitle,
        bgColor: const Color(0xFFE8F1FF),
        borderColor: const Color(0xFFBFDBFE),
        accentColor: AppColors.primaryBlue,
        icon: LucideIcons.coins,
        secondaryIcon: LucideIcons.fileCheck2,
        onTap: () => context.push('/loan'),
      ),
      _ServiceTileData(
        title: l10n.claimTileTitle,
        bgColor: const Color(0xFFFFF0E5),
        borderColor: const Color(0xFFFED7AA),
        accentColor: const Color(0xFFC2410C),
        icon: LucideIcons.car,
        secondaryIcon: LucideIcons.heartPulse,
        onTap: () => context.push('/insurance'),
      ),
      _ServiceTileData(
        title: l10n.scamTileTitle,
        bgColor: const Color(0xFFEFEBFF),
        borderColor: const Color(0xFFDDD6FE),
        accentColor: const Color(0xFF5B21B6),
        icon: LucideIcons.shieldAlert,
        secondaryIcon: LucideIcons.scanSearch,
        onTap: () => context.push('/suraksha/checker'),
      ),
    ];

    return LayoutBuilder(
      builder: (context, constraints) {
        final useWrap = constraints.maxWidth < 330 || textScale > 1.25;
        if (useWrap) {
          return Column(
            children: tiles
                .map(
                  (t) => Padding(
                    padding: const EdgeInsets.only(bottom: AppSpacing.sm),
                    child: _ServiceTileCard(data: t, horizontal: true),
                  ),
                )
                .toList(),
          );
        }

        return IntrinsicHeight(
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              for (var i = 0; i < tiles.length; i++) ...[
                Expanded(child: _ServiceTileCard(data: tiles[i])),
                if (i < tiles.length - 1) const SizedBox(width: AppSpacing.sm),
              ],
            ],
          ),
        );
      },
    );
  }
}

class _ServiceTileData {
  const _ServiceTileData({
    required this.title,
    required this.bgColor,
    required this.borderColor,
    required this.accentColor,
    required this.icon,
    required this.secondaryIcon,
    required this.onTap,
  });

  final String title;
  final Color bgColor;
  final Color borderColor;
  final Color accentColor;
  final IconData icon;
  final IconData secondaryIcon;
  final VoidCallback onTap;
}

class _ServiceTileCard extends StatelessWidget {
  const _ServiceTileCard({required this.data, this.horizontal = false});

  final _ServiceTileData data;
  final bool horizontal;

  @override
  Widget build(BuildContext context) {
    final illustration = SizedBox(
      width: 48,
      height: 44,
      child: Stack(
        alignment: Alignment.center,
        children: [
          Container(
            width: 40,
            height: 40,
            decoration: BoxDecoration(
              color: Colors.white.withValues(alpha: 0.85),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Icon(data.icon, color: data.accentColor, size: 22),
          ),
          Positioned(
            right: 0,
            bottom: 0,
            child: Container(
              padding: const EdgeInsets.all(3),
              decoration: BoxDecoration(
                color: data.accentColor,
                shape: BoxShape.circle,
                border: Border.all(color: Colors.white, width: 1.5),
              ),
              child: Icon(data.secondaryIcon, color: Colors.white, size: 10),
            ),
          ),
        ],
      ),
    );

    return Material(
      color: data.bgColor,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(AppSpacing.radiusLg),
        side: BorderSide(color: data.borderColor, width: 1),
      ),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: data.onTap,
        child: Padding(
          padding: const EdgeInsets.symmetric(
            horizontal: AppSpacing.sm,
            vertical: AppSpacing.md,
          ),
          child: horizontal
              ? Row(
                  children: [
                    illustration,
                    const SizedBox(width: AppSpacing.md),
                    Expanded(
                      child: Text(
                        data.title.replaceAll('\n', ' '),
                        style: Theme.of(context).textTheme.titleMedium
                            ?.copyWith(
                              fontSize: 14,
                              color: AppColors.primaryNavy,
                            ),
                      ),
                    ),
                    Icon(
                      LucideIcons.chevronRight,
                      size: 18,
                      color: data.accentColor,
                    ),
                  ],
                )
              : Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    illustration,
                    const SizedBox(height: AppSpacing.sm),
                    Text(
                      data.title,
                      textAlign: TextAlign.center,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(
                        fontSize: 13.5,
                        height: 1.25,
                        color: AppColors.primaryNavy,
                      ),
                    ),
                  ],
                ),
        ),
      ),
    );
  }
}
