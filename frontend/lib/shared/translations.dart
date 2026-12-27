import 'package:flutter/material.dart';

String tr(BuildContext c, String en, String hi, String mr) =>
    switch (Localizations.localeOf(c).languageCode) {
      'hi' => hi,
      'mr' => mr,
      _ => en,
    };

