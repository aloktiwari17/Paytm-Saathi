import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'voice_api.dart';

/// Tests can replace authenticated reads without intercepting writes.
final serviceReadProvider = Provider<Future<dynamic> Function(String)>(
  (ref) => (path) => VoiceApi.call(path),
);
