import 'package:flutter/foundation.dart';

/// Environment configuration supporting Chrome, Android emulator, and physical devices.
class EnvConfig {
  EnvConfig._();

  static const String _overrideBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: '',
  );

  /// Resolves the backend `/api/v1` base URL based on target platform.
  /// - Physical Android devices: pass `--dart-define=API_BASE_URL=http://<LAN_IP>:8000/api/v1`
  /// - Android Emulator: `http://10.0.2.2:8000/api/v1`
  /// - Chrome / macOS / iOS Simulator: `http://127.0.0.1:8000/api/v1`
  static String get apiBaseUrl {
    if (_overrideBaseUrl.isNotEmpty) {
      return _overrideBaseUrl;
    }
    if (kIsWeb) {
      return 'http://127.0.0.1:8000/api/v1';
    }
    if (defaultTargetPlatform == TargetPlatform.android) {
      return 'http://10.0.2.2:8000/api/v1';
    }
    return 'http://127.0.0.1:8000/api/v1';
  }
}
