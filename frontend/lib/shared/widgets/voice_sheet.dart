import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

Future<void> showSaathiVoiceSheet(BuildContext context) async {
  await context.push('/speak');
}
