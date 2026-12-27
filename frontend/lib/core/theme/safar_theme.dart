import 'package:flutter/material.dart';

import 'app_typography.dart';

ThemeData saathiTheme(bool dark, {Locale locale = const Locale('en')}) {
  final paper = dark ? const Color(0xff102424) : const Color(0xfffcf7e9);
  final sheet = dark ? const Color(0xff183332) : const Color(0xfffffaf0);
  final tea = dark ? const Color(0xff284341) : const Color(0xfff2ebd6);
  final ink = dark ? const Color(0xfffff7e7) : const Color(0xff102f31);
  final muted = dark ? const Color(0xffbed0c8) : const Color(0xff53625a);
  final green = dark ? const Color(0xff8be1cc) : const Color(0xff064b45);
  final red = dark ? const Color(0xffff9977) : const Color(0xffb73313);
  final c =
      ColorScheme.fromSeed(
        seedColor: const Color(0xff064b45),
        brightness: dark ? Brightness.dark : Brightness.light,
      ).copyWith(
        surface: paper,
        onSurface: ink,
        surfaceContainerLowest: paper,
        surfaceContainerLow: sheet,
        surfaceContainer: sheet,
        surfaceContainerHigh: tea,
        surfaceContainerHighest: tea,
        primary: green,
        onPrimary: dark ? paper : sheet,
        primaryContainer: tea,
        onPrimaryContainer: ink,
        secondary: green,
        onSecondary: dark ? paper : sheet,
        secondaryContainer: tea,
        onSecondaryContainer: green,
        tertiary: red,
        error: red,
        onSurfaceVariant: muted,
        outline: muted,
        outlineVariant: dark
            ? const Color(0xff405955)
            : const Color(0xffc9c2a8),
        surfaceTint: Colors.transparent,
      );
  final base = ThemeData(
    useMaterial3: true,
    colorScheme: c,
    fontFamily: locale.uiFont,
    fontFamilyFallback: locale.uiFallbacks,
    scaffoldBackgroundColor: paper,
  );
  final text = base.textTheme.apply(bodyColor: ink, displayColor: ink);
  final titles = text.copyWith(
    headlineMedium: text.headlineMedium?.copyWith(
      fontWeight: locale.weight(FontWeight.w800),
      letterSpacing: locale.tracking(-.85),
    ),
    headlineSmall: text.headlineSmall?.copyWith(
      fontWeight: locale.weight(FontWeight.w700),
      letterSpacing: locale.tracking(-.5),
    ),
    titleLarge: text.titleLarge?.copyWith(
      fontWeight: locale.weight(FontWeight.w700),
      letterSpacing: locale.tracking(-.45),
    ),
    titleMedium: text.titleMedium?.copyWith(
      letterSpacing: locale.tracking(-.15),
      fontWeight: locale.weight(FontWeight.w700),
    ),
    labelLarge: text.labelLarge?.copyWith(
      fontWeight: locale.weight(FontWeight.w700),
      fontSize: 15,
      letterSpacing: 0,
    ),
    bodyMedium: text.bodyMedium?.copyWith(
      fontSize: 15,
      height: 1.46,
      letterSpacing: 0,
      fontWeight: locale.weight(FontWeight.w500),
    ),
    bodyLarge: text.bodyLarge?.copyWith(
      height: 1.42,
      letterSpacing: 0,
      fontWeight: locale.weight(FontWeight.w500),
    ),
  );
  final soft = RoundedRectangleBorder(borderRadius: BorderRadius.circular(16));
  final field = OutlineInputBorder(
    borderRadius: BorderRadius.circular(12),
    borderSide: BorderSide(color: muted),
  );
  const min = Size(48, 48);
  const pill = StadiumBorder();
  final filled = FilledButton.styleFrom(
    minimumSize: min,
    shape: pill,
    backgroundColor: green,
    foregroundColor: c.onPrimary,
    textStyle: titles.labelLarge,
    padding: const EdgeInsets.symmetric(horizontal: 19, vertical: 12),
  );
  return base.copyWith(
    textTheme: titles,
    visualDensity: VisualDensity.standard,
    materialTapTargetSize: MaterialTapTargetSize.padded,
    focusColor: green.withValues(alpha: .17),
    hoverColor: green.withValues(alpha: .065),
    textSelectionTheme: TextSelectionThemeData(
      cursorColor: green,
      selectionColor: green.withValues(alpha: .21),
      selectionHandleColor: green,
    ),
    scrollbarTheme: ScrollbarThemeData(
      radius: const Radius.circular(12),
      thickness: const WidgetStatePropertyAll(6),
      thumbColor: WidgetStateProperty.resolveWith(
        (states) => green.withValues(
          alpha: states.contains(WidgetState.dragged) ? .65 : .32,
        ),
      ),
    ),
    canvasColor: paper,
    cardColor: sheet,
    dividerColor: c.outlineVariant,
    iconTheme: IconThemeData(color: ink, size: 22),
    appBarTheme: AppBarTheme(
      backgroundColor: paper,
      foregroundColor: ink,
      elevation: 0,
      scrolledUnderElevation: 0,
      centerTitle: false,
      titleTextStyle: titles.titleLarge,
      toolbarHeight: 70,
      titleSpacing: 16,
    ),
    cardTheme: CardThemeData(
      elevation: 0,
      color: sheet,
      shape: soft,
      clipBehavior: Clip.antiAlias,
      margin: const EdgeInsets.symmetric(vertical: 6),
    ),
    listTileTheme: ListTileThemeData(
      iconColor: green,
      shape: soft,
      selectedTileColor: tea,
      titleTextStyle: titles.titleMedium,
      subtitleTextStyle: titles.bodyMedium?.copyWith(color: muted),
    ),
    expansionTileTheme: const ExpansionTileThemeData(
      shape: Border(),
      collapsedShape: Border(),
    ),
    filledButtonTheme: FilledButtonThemeData(style: filled),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: filled.copyWith(elevation: const WidgetStatePropertyAll(0)),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: min,
        shape: pill,
        side: BorderSide(color: c.outlineVariant),
        foregroundColor: green,
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(
        minimumSize: min,
        foregroundColor: green,
        textStyle: titles.labelLarge,
      ),
    ),
    iconButtonTheme: IconButtonThemeData(
      style: IconButton.styleFrom(minimumSize: min),
    ),
    segmentedButtonTheme: SegmentedButtonThemeData(
      style: SegmentedButton.styleFrom(
        selectedBackgroundColor: green,
        selectedForegroundColor: c.onPrimary,
        side: BorderSide.none,
        backgroundColor: tea,
      ),
    ),
    chipTheme: base.chipTheme.copyWith(
      shape: pill,
      side: BorderSide.none,
      backgroundColor: tea,
      selectedColor: green,
      checkmarkColor: c.onPrimary,
      labelStyle: titles.labelLarge!.copyWith(
        color: WidgetStateColor.resolveWith((states) {
          if (states.contains(WidgetState.disabled)) return muted;
          return states.contains(WidgetState.selected) ? c.onPrimary : ink;
        }),
        fontWeight: locale.weight(FontWeight.w600),
      ),
    ),
    sliderTheme: base.sliderTheme.copyWith(
      activeTrackColor: green,
      inactiveTrackColor: c.outlineVariant,
      trackHeight: 5,
      thumbColor: green,
      thumbShape: const RoundSliderThumbShape(enabledThumbRadius: 10),
      overlayColor: green.withValues(alpha: .12),
    ),
    switchTheme: SwitchThemeData(
      trackColor: WidgetStateProperty.resolveWith(
        (s) => s.contains(WidgetState.disabled)
            ? null
            : s.contains(WidgetState.selected)
            ? green
            : tea,
      ),
    ),
    checkboxTheme: CheckboxThemeData(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(5)),
    ),
    radioTheme: const RadioThemeData(
      materialTapTargetSize: MaterialTapTargetSize.padded,
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      hintStyle: titles.bodyLarge?.copyWith(color: muted),
      labelStyle: titles.bodyLarge?.copyWith(color: muted),
      helperMaxLines: 4,
      errorMaxLines: 5,
      errorStyle: titles.bodyMedium?.copyWith(color: red),
      floatingLabelStyle: titles.labelLarge?.copyWith(color: green),
      fillColor: sheet,
      border: field,
      enabledBorder: field,
      focusedBorder: field.copyWith(
        borderSide: BorderSide(color: green, width: 2),
      ),
      errorBorder: field.copyWith(borderSide: BorderSide(color: red)),
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 15),
    ),
    dialogTheme: DialogThemeData(
      backgroundColor: sheet,
      shape: soft,
      titleTextStyle: titles.titleLarge,
    ),
    bottomSheetTheme: BottomSheetThemeData(
      backgroundColor: sheet,
      modalBackgroundColor: sheet,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      dragHandleColor: c.outlineVariant,
    ),
    popupMenuTheme: PopupMenuThemeData(
      color: sheet,
      shape: soft,
      elevation: 4,
      shadowColor: ink.withValues(alpha: .18),
      textStyle: titles.bodyLarge,
      position: PopupMenuPosition.under,
    ),
    menuTheme: MenuThemeData(
      style: MenuStyle(
        backgroundColor: WidgetStatePropertyAll(sheet),
        shape: WidgetStatePropertyAll(soft),
      ),
    ),
    snackBarTheme: SnackBarThemeData(
      behavior: SnackBarBehavior.floating,
      actionTextColor: dark ? paper : const Color(0xffffc358),
      backgroundColor: ink,
      contentTextStyle: titles.bodyMedium?.copyWith(color: paper),
      shape: soft,
    ),
    tooltipTheme: TooltipThemeData(
      decoration: BoxDecoration(
        color: ink,
        borderRadius: BorderRadius.circular(10),
      ),
      textStyle: titles.bodyMedium?.copyWith(color: paper),
    ),
    progressIndicatorTheme: ProgressIndicatorThemeData(
      color: green,
      linearTrackColor: tea,
      linearMinHeight: 4,
      borderRadius: BorderRadius.circular(10),
    ),
    dividerTheme: DividerThemeData(
      color: c.outlineVariant,
      thickness: .6,
      space: 20,
    ),
    badgeTheme: BadgeThemeData(backgroundColor: red, textColor: paper),
    datePickerTheme: DatePickerThemeData(
      backgroundColor: sheet,
      headerBackgroundColor: sheet,
      headerForegroundColor: ink,
      shape: soft,
    ),
  );
}
