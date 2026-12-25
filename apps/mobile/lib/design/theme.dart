import 'package:flutter/material.dart';

import 'tokens.g.dart';

export 'tokens.g.dart';

/// Material theme generated from the design tokens (apps/design_tokens.json).
/// Minimal: white pages, dark text, thin rules instead of boxes. Red is only for destructive actions.
ThemeData buildTheme() {
  final scheme = ColorScheme.fromSeed(
    seedColor: TColor.ink,
    primary: TColor.ink,
    secondary: TColor.marigold,
    surface: TColor.lightBackground,
    onSurface: TColor.lightText,
    onPrimary: TColor.lightOnBrand,
    error: TColor.bad,
    outline: TColor.lightTextMuted,
    outlineVariant: TColor.lightBorder,
  );
  const text = TextTheme(
    displaySmall: TextStyle(fontSize: TType.display, fontWeight: TFont.semibold),
    headlineMedium: TextStyle(fontSize: TType.headline, fontWeight: TFont.semibold),
    titleLarge: TextStyle(fontSize: TType.title, fontWeight: TFont.semibold),
    titleMedium: TextStyle(fontSize: TType.titleSmall + 1, fontWeight: TFont.semibold),
    bodyLarge: TextStyle(fontSize: TType.body),
    bodyMedium: TextStyle(fontSize: TType.body),
    bodySmall: TextStyle(fontSize: TType.bodySmall),
    labelSmall: TextStyle(fontSize: TType.caption),
  );
  const shape = RoundedRectangleBorder(borderRadius: BorderRadius.all(Radius.circular(TRadius.md)));
  const buttonText = TextStyle(fontSize: TType.body + 1, fontWeight: TFont.semibold, fontFamily: TFont.bangla);
  BorderSide focusOr(Set<WidgetState> states, BorderSide side) =>
      states.contains(WidgetState.focused) ? const BorderSide(color: TColor.lightTextMuted, width: 3) : side;
  OutlineInputBorder input(Color color, double width) => OutlineInputBorder(
    borderRadius: BorderRadius.circular(TRadius.md),
    borderSide: BorderSide(color: color, width: width),
  );
  return ThemeData(
    useMaterial3: true,
    colorScheme: scheme,
    fontFamily: TFont.bangla,
    textTheme: text.apply(bodyColor: TColor.lightText, displayColor: TColor.lightText),
    scaffoldBackgroundColor: TColor.lightBackground,
    appBarTheme: const AppBarTheme(
      backgroundColor: TColor.lightBackground,
      foregroundColor: TColor.ink,
      elevation: 0,
      scrolledUnderElevation: 0,
      centerTitle: false,
      titleTextStyle: TextStyle(
        fontFamily: TFont.bangla,
        fontSize: TType.title,
        fontWeight: TFont.semibold,
        color: TColor.ink,
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: ButtonStyle(
        minimumSize: WidgetStateProperty.all(const Size.fromHeight(TLayout.buttonHeight)),
        shape: WidgetStateProperty.all(shape),
        textStyle: WidgetStateProperty.all(buttonText),
        side: WidgetStateProperty.resolveWith((states) => focusOr(states, BorderSide.none)),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: ButtonStyle(
        minimumSize: WidgetStateProperty.all(const Size(0, 48)),
        padding: WidgetStateProperty.all(const EdgeInsets.symmetric(horizontal: TSpace.md)),
        backgroundColor: WidgetStateProperty.all(TColor.lightSurface),
        shape: WidgetStateProperty.all(shape),
        textStyle: WidgetStateProperty.all(buttonText.copyWith(fontSize: TType.body)),
        side: WidgetStateProperty.resolveWith(
          (states) => focusOr(states, const BorderSide(color: TColor.lightTextMuted, width: 1)),
        ),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: TColor.lightSurface,
      border: input(TColor.lightTextMuted, 1),
      enabledBorder: input(TColor.lightTextMuted, 1),
      focusedBorder: input(TColor.ink, 2),
    ),
    switchTheme: SwitchThemeData(
      trackColor: WidgetStateProperty.resolveWith(
        (states) => states.contains(WidgetState.selected) ? TColor.good : TColor.lightSurface,
      ),
    ),
    listTileTheme: const ListTileThemeData(
      contentPadding: EdgeInsets.zero,
      iconColor: TColor.lightTextMuted,
      titleTextStyle: TextStyle(
        fontFamily: TFont.bangla,
        fontSize: TType.body,
        fontWeight: TFont.medium,
        color: TColor.lightText,
        height: 1.3,
      ),
      subtitleTextStyle: TextStyle(
        fontFamily: TFont.bangla,
        fontSize: TType.bodySmall,
        color: TColor.lightTextMuted,
        height: 1.35,
      ),
    ),
    dividerTheme: const DividerThemeData(color: TColor.lightBorder, thickness: 1, space: 1),
    progressIndicatorTheme: const ProgressIndicatorThemeData(color: TColor.ink, linearTrackColor: TColor.lightBorder),
    snackBarTheme: const SnackBarThemeData(
      backgroundColor: TColor.ink,
      actionTextColor: TColor.lightOnBrand,
      behavior: SnackBarBehavior.floating,
      shape: shape,
    ),
    dialogTheme: const DialogThemeData(backgroundColor: TColor.lightSurface, shape: shape),
    bottomSheetTheme: const BottomSheetThemeData(
      backgroundColor: TColor.lightSurface,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(TRadius.lg))),
    ),
    // Visible keyboard focus on desktop and web
    focusColor: TColor.ink.withValues(alpha: 0.12),
    // Cards only group content; they have no box of their own
    cardTheme: const CardThemeData(
      margin: EdgeInsets.symmetric(vertical: TSpace.xs),
      color: Colors.transparent,
      elevation: 0,
      shape: RoundedRectangleBorder(),
    ),
  );
}

Color bandColor(String band) => switch (band) {
  'Excellent' => TColor.bandExcellent,
  'Good' => TColor.bandGood,
  'Fair' => TColor.bandFair,
  _ => TColor.bandBuilding,
};

/// Animation length that honours the platform "reduce motion" setting.
Duration motion(BuildContext context, int millis) =>
    MediaQuery.maybeDisableAnimationsOf(context) ?? false ? Duration.zero : Duration(milliseconds: millis);
