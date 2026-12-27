import 'package:flutter/material.dart';

import '../../core/theme/app_typography.dart';
import '../../core/theme/safar_art.dart';

class SafarAction extends StatelessWidget {
  const SafarAction(
    this.label,
    this.onPressed, {
    super.key,
    this.icon = Icons.arrow_forward_rounded,
    this.busy = false,
  });
  final String label;
  final VoidCallback? onPressed;
  final IconData icon;
  final bool busy;
  @override
  Widget build(BuildContext context) => FilledButton(
    onPressed: busy ? null : onPressed,
    style: FilledButton.styleFrom(
      padding: const EdgeInsets.fromLTRB(20, 7, 7, 7),
    ),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Flexible(child: Text(label, textAlign: TextAlign.center)),
        const SizedBox(width: 14),
        CircleAvatar(
          radius: 17,
          backgroundColor: busy || onPressed == null
              ? Theme.of(context).colorScheme.surface
              : const Color(0xffffb328),
          child: busy
              ? const SizedBox.square(
                  dimension: 18,
                  child: CircularProgressIndicator(strokeWidth: 2),
                )
              : Icon(icon, color: const Color(0xff102f31), size: 20),
        ),
      ],
    ),
  );
}

class SafarCaption extends StatelessWidget {
  const SafarCaption(this.text, {super.key, this.color});
  final String text;
  final Color? color;
  @override
  Widget build(BuildContext context) {
    final locale = Localizations.localeOf(context);
    return Text(
      text.toUpperCase(),
      style: TextStyle(
        color: color ?? Theme.of(context).colorScheme.tertiary,
        fontSize: locale.usesYatra ? 15 : 12,
        letterSpacing: locale.tracking(1.25),
        fontWeight: locale.weight(FontWeight.w800),
      ),
    );
  }
}

class SafarSection extends StatelessWidget {
  const SafarSection(this.title, {super.key, this.subtitle, this.action});
  final String title;
  final String? subtitle;
  final Widget? action;
  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final copy = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      mainAxisSize: MainAxisSize.min,
      children: [
        Semantics(
          header: true,
          child: Text(title, style: theme.textTheme.titleLarge),
        ),
        if (subtitle != null) ...[
          const SizedBox(height: 5),
          Text(
            subtitle!,
            style: TextStyle(color: theme.colorScheme.onSurfaceVariant),
          ),
        ],
      ],
    );
    if (action == null) return copy;
    return LayoutBuilder(
      builder: (context, box) =>
          box.maxWidth < MediaQuery.textScalerOf(context).scale(300)
          ? Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [copy, action!],
            )
          : Row(
              children: [
                Expanded(child: copy),
                const SizedBox(width: 8),
                ConstrainedBox(
                  constraints: BoxConstraints(maxWidth: box.maxWidth * .45),
                  child: action!,
                ),
              ],
            ),
    );
  }
}

class SafarFigure extends StatelessWidget {
  const SafarFigure(
    this.label,
    this.value, {
    super.key,
    this.emphasis = false,
    this.color,
  });
  final String label, value;
  final bool emphasis;
  final Color? color;
  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final name = Text(
      label,
      style: emphasis
          ? theme.textTheme.titleMedium
          : TextStyle(color: theme.colorScheme.onSurfaceVariant),
    );
    final figure = Text(
      value,
      textAlign: TextAlign.end,
      style:
          (emphasis ? theme.textTheme.titleLarge : theme.textTheme.titleMedium)
              ?.copyWith(
                color: color,
                fontFeatures: const [FontFeature.tabularFigures()],
              ),
    );
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 7),
      child: MergeSemantics(
        child: LayoutBuilder(
          builder: (context, box) {
            final scale = MediaQuery.textScalerOf(context).scale(16) / 16;
            if (box.maxWidth < 255 * scale ||
                value.length * 10 * scale > box.maxWidth * .56)
              return Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [name, figure],
              );
            return Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Flexible(flex: 6, child: name),
                const SizedBox(width: 12),
                Flexible(flex: 5, child: figure),
              ],
            );
          },
        ),
      ),
    );
  }
}

class SafarNotice extends StatelessWidget {
  const SafarNotice(
    this.message, {
    super.key,
    this.icon = Icons.info_outline_rounded,
    this.error = false,
    this.action,
    this.onPressed,
  });
  final String message;
  final IconData icon;
  final bool error;
  final String? action;
  final VoidCallback? onPressed;
  @override
  Widget build(BuildContext context) {
    final c = Theme.of(context).colorScheme;
    return Semantics(
      liveRegion: error,
      child: Material(
        color: error
            ? Color.alphaBlend(c.error.withValues(alpha: .07), c.surface)
            : c.surfaceContainerHigh,
        borderRadius: BorderRadius.circular(16),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 13),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Icon(
                    error ? Icons.error_outline_rounded : icon,
                    size: 21,
                    color: error ? c.error : c.primary,
                  ),
                  const SizedBox(width: 10),
                  Expanded(child: Text(message)),
                ],
              ),
              if (action != null)
                TextButton(onPressed: onPressed, child: Text(action!)),
            ],
          ),
        ),
      ),
    );
  }
}

class SafarRow extends StatelessWidget {
  const SafarRow(
    this.title, {
    super.key,
    required this.leading,
    required this.onTap,
    this.subtitle,
    this.meta,
    this.compact = false,
  });
  final String title;
  final String? subtitle;
  final Widget leading;
  final Widget? meta;
  final VoidCallback? onTap;
  final bool compact;
  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Semantics(
      button: true,
      enabled: onTap != null,
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(16),
          child: Padding(
            padding: EdgeInsets.symmetric(
              vertical: compact ? 11 : 16,
              horizontal: compact ? 10 : 14,
            ),
            child: Row(
              children: [
                leading,
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(title, style: theme.textTheme.titleMedium),
                      if (subtitle != null) ...[
                        const SizedBox(height: 3),
                        Text(
                          subtitle!,
                          style: TextStyle(
                            color: theme.colorScheme.onSurfaceVariant,
                            fontSize: compact ? 13 : 14,
                          ),
                        ),
                      ],
                      if (meta != null) ...[const SizedBox(height: 6), meta!],
                    ],
                  ),
                ),
                const SizedBox(width: 6),
                Icon(
                  Icons.chevron_right_rounded,
                  color: theme.colorScheme.primary,
                  size: 22,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class SafarPrompt extends StatelessWidget {
  const SafarPrompt({
    super.key,
    required this.spot,
    required this.title,
    required this.detail,
    this.action,
    this.onPressed,
    this.icon = Icons.arrow_forward_rounded,
  });
  final int spot;
  final String title, detail;
  final String? action;
  final IconData icon;
  final VoidCallback? onPressed;
  @override
  Widget build(BuildContext context) => Material(
    color: Theme.of(context).colorScheme.surfaceContainerLow,
    borderRadius: BorderRadius.circular(22),
    child: Padding(
      padding: const EdgeInsets.all(22),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SafarSpot(spot, 74),
          const SizedBox(height: 8),
          SafarSection(title, subtitle: detail),
          if (action != null) ...[
            const SizedBox(height: 17),
            SafarAction(action!, onPressed, icon: icon),
          ],
        ],
      ),
    ),
  );
}
