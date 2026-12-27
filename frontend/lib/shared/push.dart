import 'dart:async';

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../app/dashboard_shell.dart' show words;
import '../core/storage/local_prefs.dart';
import 'voice_api.dart';

final pushMessenger = GlobalKey<ScaffoldMessengerState>();

class PushService extends ChangeNotifier {
  static final instance = PushService();
  static const storage = FlutterSecureStorage();
  static const key = 'saathi.push.device';
  static const options = FirebaseOptions(
    apiKey: String.fromEnvironment('FCM_API_KEY'),
    appId: String.fromEnvironment('FCM_APP_ID'),
    messagingSenderId: String.fromEnvironment('FCM_SENDER_ID'),
    projectId: String.fromEnvironment('FCM_PROJECT_ID'),
  );
  static const vapid = String.fromEnvironment('FCM_VAPID');
  bool get configured =>
      [
        options.apiKey,
        options.appId,
        options.messagingSenderId,
        options.projectId,
      ].every((v) => v.isNotEmpty) &&
      (kIsWeb
          ? vapid.isNotEmpty
          : [
              TargetPlatform.android,
              TargetPlatform.iOS,
            ].contains(defaultTargetPlatform));
  bool enabled = false, busy = false, started = false, initialized = false;
  bool launch = Uri.base.queryParameters['saathiPush'] == 'history';
  bool splashDone = false;
  String language = 'en';
  String? error;
  VoidCallback? open, refresh;
  Future<void> pending = Future.value();

  bool consumeLaunch() {
    splashDone = true;
    final result = launch;
    launch = false;
    return result;
  }

  void start(String code) {
    if (started) return;
    started = true;
    language = code;
    scheduleMicrotask(
      () => _enqueue(() async {
        enabled = (await storage.read(key: key)) != null;
        if (!configured || !enabled) return;
        await _init();
        if (enabled) await _sync();
      }),
    );
  }

  void languageChanged(String code) {
    language = code;
    _enqueue(() async {
      if (enabled && configured) await _sync();
    });
  }

  Future<void> _enqueue(Future<void> Function() job) {
    final operation = pending.then<void>((_) async {
      busy = true;
      error = null;
      notifyListeners();
      try {
        await job();
      } catch (_) {
        error ??= 'Could not sync. Try again.|सिंक नहीं हुआ। फिर कोशिश करें।|सिंक झाले नाही. पुन्हा प्रयत्न करा.|Sync nahi hua. Retry karo.';
        rethrow;
      } finally {
        busy = false;
        notifyListeners();
      }
    });
    pending = operation.catchError((Object _) {});
    return operation;
  }

  Future<void> _init() async {
    if (initialized) return;
    if (Firebase.apps.isEmpty) await Firebase.initializeApp(options: options);
    final fcm = FirebaseMessaging.instance;
    FirebaseMessaging.onMessage.listen((event) {
      if (event.data['destination'] != 'history') return;
      refresh?.call();
      final body = event.notification?.body;
      if (body != null)
        pushMessenger.currentState?.showSnackBar(
          SnackBar(
            content: Text(body),
            action: SnackBarAction(
              label:
                  const {
                    'hi': 'देखें',
                    'mr': 'पाहा',
                    'hinglish': 'Dekho',
                  }[language] ??
                  'View',
              onPressed: () => open?.call(),
            ),
          ),
        );
    });
    FirebaseMessaging.onMessageOpenedApp.listen((event) {
      if (event.data['destination'] == 'history') open?.call();
    });
    fcm.onTokenRefresh.listen((token) {
      _enqueue(() async {
        if (enabled) await _register(token);
      });
    }, onError: (Object _) {});
    initialized = true;
    if (!kIsWeb &&
        (await fcm.getInitialMessage())?.data['destination'] == 'history') {
      if (splashDone) {
        open?.call();
      } else {
        launch = true;
      }
    }
  }

  Future<void> _register(String token) async {
    final previous = await storage.read(key: key);
    await VoiceApi.call(
      '/me/push/devices',
      method: 'PUT',
      body: {
        'token': token,
        'language': language,
        if (previous != null) 'previous': previous,
      },
    );
    await storage.write(key: key, value: token);
    enabled = true;
  }

  Future<void> _sync() async {
    final fcm = FirebaseMessaging.instance;
    final status = (await fcm.getNotificationSettings()).authorizationStatus;
    if (status != AuthorizationStatus.authorized &&
        status != AuthorizationStatus.provisional) {
      await _unsubscribe();
      error = 'Allow notifications in device settings.|डिवाइस सेटिंग्स में सूचना की अनुमति दें।|डिव्हाइस सेटिंग्जमध्ये सूचना सुरू करा.|Device settings mein notifications allow karo.';
      return;
    }
    if (!kIsWeb) await fcm.setAutoInitEnabled(true);
    final token = await fcm.getToken(vapidKey: kIsWeb ? vapid : null);
    if (token == null) throw StateError('No push token');
    await _register(token);
  }

  Future<void> enable() => _enqueue(() async {
    await _init();
    await FirebaseMessaging.instance.requestPermission(
      alert: true,
      sound: true,
      badge: true,
    );
    await _sync();
  });
  Future<void> _unsubscribe() async {
    final token = await storage.read(key: key);
    if (token != null) {
      await VoiceApi.call('/me/push/unsubscribe', body: {'token': token});
      await storage.delete(key: key);
    }
    enabled = false;
    if (initialized && !kIsWeb) {
      await FirebaseMessaging.instance.setAutoInitEnabled(false);
    }
  }

  Future<void> disable() => _enqueue(_unsubscribe);
}

class PushSwitch extends ConsumerWidget {
  const PushSwitch({super.key});
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = words(ref.watch(languageProvider));
    final push = PushService.instance;
    return ListenableBuilder(
      listenable: push,
      builder: (_, child) => SwitchListTile(
        secondary: const Icon(Icons.notifications_outlined),
        title: Text(
          t(
            'Case notifications|केस की सूचनाएँ|प्रकरणाच्या सूचना|Case notifications',
          ),
        ),
        subtitle: Text(
          t(
            push.error ??
                (!push.configured
                    ? 'Push is not configured on this device.|इस डिवाइस पर पुश सेटअप नहीं है।|या डिव्हाइसवर पुश सेटअप नाही.|Is device par push setup nahi hai.'
                    : 'Show claim, loan and complaint updates on this device.|इस डिवाइस पर दावे, ऋण और शिकायत की सूचनाएँ पाएँ।|या डिव्हाइसवर दावा, कर्ज व तक्रारीच्या सूचना मिळवा.|Is device par claim, loan aur complaint ke updates pao.'),
          ),
        ),
        value: push.enabled,
        onChanged: push.busy || (!push.configured && !push.enabled)
            ? null
            : (v) {
                if (v) {
                  push.enable();
                } else {
                  push.disable();
                }
              },
      ),
    );
  }
}
