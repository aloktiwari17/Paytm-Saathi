import 'package:flutter/material.dart';
import 'package:saathi/core/theme/safar_art.dart';

class SaathiBrandMark extends StatelessWidget {
  const SaathiBrandMark({super.key});
  @override
  Widget build(BuildContext context) =>
      const FittedBox(fit: BoxFit.scaleDown, child: SafarLogo(155));
}
