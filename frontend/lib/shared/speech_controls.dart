import 'dart:async';
import 'dart:typed_data';

import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:record/record.dart';

import '../core/storage/local_prefs.dart';
import '../l10n/app_localizations.dart';
import 'voice_api.dart';
import 'speech_chunks.dart';

import 'translations.dart';
import 'widgets/safar_controls.dart';

enum _SpeechAccess { denied, sample, paid }

Future<_SpeechAccess> _permission(BuildContext context, int count) async {
  final cfg = await VoiceApi.call('/speech/config');
  if (!context.mounted) return _SpeechAccess.denied;
  String t(String en, String hi, String mr) => tr(context, en, hi, mr);
  if (cfg['mock'] == true) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          t(
            'Demo voice uses sample text and silent audio.',
            'डेमो में नमूना पाठ और मूक ऑडियो है।',
            'डेमोमध्ये नमुना मजकूर आणि मूक ऑडिओ आहे.',
          ),
        ),
      ),
    );
    return _SpeechAccess.sample;
  }
  final remaining = cfg['remaining'] as int;
  final agreed =
      await showDialog<bool>(
        context: context,
        builder: (c) => AlertDialog(
          title: Text(t('Paid speech', 'सशुल्क आवाज़', 'सशुल्क आवाज')),
          content: Text(
            t(
              'Send to Sarvam? $count requests, $remaining remaining today.',
              'Sarvam को भेजें? $count अनुरोध, आज $remaining शेष।',
              'Sarvam ला पाठवायचे? $count विनंत्या, आज $remaining शिल्लक.',
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(c, false),
              child: Text(MaterialLocalizations.of(c).cancelButtonLabel),
            ),
            if (count <= remaining)
              FilledButton(
                onPressed: () => Navigator.pop(c, true),
                child: Text(t('Allow', 'अनुमति दें', 'परवानगी द्या')),
              ),
          ],
        ),
      ) ??
      false;
  return agreed ? _SpeechAccess.paid : _SpeechAccess.denied;
}

class ListenButton extends ConsumerStatefulWidget {
  const ListenButton({super.key, required this.text, this.enabled = true});
  final String text;
  final bool enabled;
  @override
  ConsumerState<ListenButton> createState() => _ListenState();
}

class _ListenState extends ConsumerState<ListenButton> {
  AudioPlayer? player;
  Completer<void>? playing;
  bool busy = false;
  @override
  void dispose() {
    final active = playing;
    if (active != null && !active.isCompleted) active.complete();
    player?.dispose();
    super.dispose();
  }

  Future<void> listen() async {
    setState(() => busy = true);
    try {
      final lang = ref.read(languageProvider).code;
      final parts = <String>[];
      var remaining = widget.text.trim();
      while (remaining.length > 2400) {
        var split = remaining.lastIndexOf(RegExp(r'\s'), 2400);
        if (split < 1)
          split = remaining.codeUnitAt(2399) >> 10 == 54 ? 2399 : 2400;
        parts.add(remaining.substring(0, split));
        remaining = remaining.substring(split).trimLeft();
      }
      if (remaining.isNotEmpty) parts.add(remaining);
      if (parts.isEmpty) return;
      final access = await _permission(context, parts.length);
      if (!mounted || access == _SpeechAccess.denied) return;
      final audio = player ??= AudioPlayer();
      for (final part in parts) {
        if (!mounted) return;
        final bytes = await VoiceApi.call(
          '/speech/synthesize',
          allowPaid: access == _SpeechAccess.paid,
          bytes: true,
          body: {
            'text': part,
            'language': lang == 'hinglish' ? 'hinglish' : '$lang-IN',
          },
        );
        if (!mounted) return;
        final end = Completer<void>();
        playing = end;
        final listener = audio.onPlayerComplete.listen((_) {
          if (!end.isCompleted) end.complete();
        });
        try {
          await audio.play(
            BytesSource(
              Uint8List.fromList(List<int>.from(bytes)),
              mimeType: 'audio/wav',
            ),
          );
          await end.future.timeout(const Duration(minutes: 6));
        } finally {
          await listener.cancel();
        }
      }
    } catch (_) {
      if (mounted)
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              tr(
                context,
                'Audio unavailable',
                'आवाज़ उपलब्ध नहीं',
                'आवाज उपलब्ध नाही',
              ),
            ),
          ),
        );
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => TextButton.icon(
    onPressed: widget.enabled && !busy ? listen : null,
    icon: const Icon(Icons.volume_up),
    label: Text(tr(context, 'Listen', 'सुनें', 'ऐका')),
  );
}

class VoiceInput extends ConsumerStatefulWidget {
  const VoiceInput({
    super.key,
    required this.controller,
    required this.onVoice,
    this.enabled = true,
    this.onUncertain,
    this.onActivity,
    this.compact = false,
  });
  final bool compact;
  final TextEditingController controller;
  final VoidCallback onVoice;
  final ValueChanged<bool>? onActivity;
  final ValueChanged<bool>? onUncertain;
  final bool enabled;
  @override
  ConsumerState<VoiceInput> createState() => _VoiceState();
}

class _VoiceState extends ConsumerState<VoiceInput> {
  bool busy = false, recording = false;
  String error = '';
  @override
  void dispose() {
    timer?.cancel();
    _recorder?.dispose();
    super.dispose();
  }

  AudioRecorder? _recorder;

  AudioRecorder get recorder => _recorder ??= AudioRecorder();

  final audio = BytesBuilder(copy: true);
  Timer? timer;
  int seconds = 0;
  SpeechBatch? pending;
  bool streamError = false;
  Completer<void>? finished;
  String get lang => ref.read(languageProvider).code;
  String get locale => lang == 'hinglish' ? 'hinglish' : '$lang-IN';
  String t(String a, String b, String c) => tr(context, a, b, c);
  Future<void> run(Future<void> Function() work) async {
    if (!mounted || busy) return;
    setState(() {
      busy = true;
      error = '';
    });
    try {
      widget.onActivity?.call(true);
      await work();
    } catch (_) {
      if (mounted) {
        error = t(
          'Retry or use text.',
          'फिर कोशिश करें या लिखें।',
          'पुन्हा प्रयत्न करा किंवा लिहा.',
        );
      }
    } finally {
      if (mounted) {
        setState(() => busy = false);
        widget.onActivity?.call(recording || pending != null);
      }
    }
  }

  Future<void> mic() async {
    if (!recording) {
      if (!mounted) return;
      if (widget.controller.text.trim().isNotEmpty) {
        final proceed = await showDialog<bool>(
          context: context,
          builder: (ctx) => AlertDialog(
            title: Text(
              t(
                'Replace this text with your voice?',
                'बोलकर इस लेख को बदलें?',
                'बोलून हा मजकूर बदलायचा?',
              ),
            ),
            content: Text(
              t(
                'A completed transcript will replace what you typed.',
                'आवाज़ से बना लेख आपके टाइप किए शब्दों की जगह लेगा।',
                'लिप्यंतर पूर्ण झाल्यावर टाइप केलेला मजकूर बदलेल.',
              ),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(ctx, false),
                child: Text(MaterialLocalizations.of(ctx).cancelButtonLabel),
              ),
              FilledButton(
                onPressed: () => Navigator.pop(ctx, true),
                child: Text(t('Record', 'रिकॉर्ड करें', 'रेकॉर्ड करा')),
              ),
            ],
          ),
        );
        if (!mounted || proceed != true) return;
      }
      if (!await recorder.hasPermission()) {
        if (mounted)
          error = t(
            'Microphone access is off. Enable it in your device settings or type below.',
            'माइक की अनुमति नहीं है। सेटिंग में अनुमति दें या लिखें।',
            'माइकला परवानगी नाही. सेटिंगमध्ये परवानगी द्या किंवा लिहा.',
          );
        return;
      }
      if (!mounted) return;
      audio.clear();
      streamError = false;
      final stream = await recorder.startStream(
        const RecordConfig(
          encoder: AudioEncoder.pcm16bits,
          sampleRate: 16000,
          numChannels: 1,
        ),
      );
      if (!mounted) return;
      final end = Completer<void>();
      finished = end;
      stream.listen(
        audio.add,
        onDone: () => end.complete(),
        onError: (_) {
          streamError = true;
        },
      );
      recording = true;
      seconds = 0;
      timer = Timer.periodic(const Duration(seconds: 1), (clock) {
        if (mounted) setState(() => seconds = clock.tick);
      });
    } else {
      timer?.cancel();
      recording = false;
      await recorder.stop();
      await finished!.future.timeout(const Duration(seconds: 4));
      if (!mounted) return;
      if (audio.isEmpty || streamError) throw StateError('Incomplete audio');
      pending = SpeechBatch(audio.takeBytes(), locale);
      await transcribePending();
    }
  }

  Future<void> transcribePending() async {
    final batch = pending!;
    final access = await _permission(context, batch.clips.length - batch.next);
    if (access == _SpeechAccess.denied) return;
    while (mounted && batch.next < batch.clips.length) {
      setState(() {});
      await batch.sendNext(
        (pcm, lang) => VoiceApi.transcribe(
          pcm,
          lang,
          allowPaid: access == _SpeechAccess.paid,
          onUncertain: (v) => batch.uncertain = batch.uncertain || v,
        ),
      );
    }
    if (!mounted) return;
    widget.controller.text = batch.transcript;
    pending = null;
    widget.onVoice();
    widget.onUncertain?.call(batch.uncertain);
    if (batch.uncertain)
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            t(
              'Review the transcript, especially amounts and dates.',
              'शब्द, रकम और तारीख जाँचें।',
              'मजकूर, रक्कम व तारीख तपासा.',
            ),
          ),
        ),
      );
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final theme = Theme.of(context), c = theme.colorScheme;
    final permissionHint = t(
      'Tap stop when finished. Long recordings use multiple Sarvam requests. Never share secret codes.',
      'बोलने के बाद रोकें। लंबी रिकॉर्डिंग में कई Sarvam अनुरोध लगते हैं। गुप्त कोड न बताएं।',
      'बोलून झाल्यावर थांबा. लांब रेकॉर्डिंगसाठी अनेक Sarvam विनंत्या लागतात. गुप्त कोड सांगू नका.',
    );
    final micButton = recording
        ? FilledButton.icon(
            onPressed: busy ? null : () => run(mic),
            style: FilledButton.styleFrom(
              backgroundColor: c.error,
              foregroundColor: c.surface,
            ),
            icon: const Icon(Icons.stop_circle_outlined),
            label: Text(
              t('Stop and transcribe', 'रोकें और लिखें', 'थांबा व मजकूर मिळवा'),
            ),
          )
        : OutlinedButton.icon(
            onPressed: busy || !widget.enabled || pending != null
                ? null
                : () => run(mic),
            icon: busy
                ? const SizedBox.square(
                    dimension: 17,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.mic_none_rounded, size: 21),
            label: Text(l.navSpeak),
            style: OutlinedButton.styleFrom(
              padding: const EdgeInsets.symmetric(horizontal: 14),
            ),
          );
    final info = IconButton(
      tooltip: t(
        'About voice input',
        'आवाज़ से लिखने की जानकारी',
        'आवाजाने लिहिण्याची माहिती',
      ),
      icon: const Icon(Icons.info_outline_rounded, size: 19),
      onPressed: () => showDialog<void>(
        context: context,
        builder: (ctx) => AlertDialog(
          title: Text(l.navSpeak),
          content: Text(permissionHint),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx),
              child: Text(MaterialLocalizations.of(ctx).okButtonLabel),
            ),
          ],
        ),
      ),
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (pending == null)
          Wrap(
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 4,
            children: [
              micButton,
              if (recording)
                Text(
                  '${seconds ~/ 60}:${(seconds % 60).toString().padLeft(2, '0')}',
                  style: theme.textTheme.titleMedium?.copyWith(
                    color: c.error,
                    fontFeatures: const [FontFeature.tabularFigures()],
                  ),
                )
              else if (!widget.compact)
                Text(
                  t('or type below', 'या नीचे लिखें', 'किंवा खाली लिहा'),
                  style: theme.textTheme.bodyMedium?.copyWith(
                    color: c.onSurfaceVariant,
                  ),
                ),
              info,
            ],
          ),
        if (pending != null) ...[
          const SizedBox(height: 8),
          Text(
            "${t('Audio segment', 'ऑडियो भाग', 'ध्वनी भाग')} ${(pending!.next + 1).clamp(1, pending!.clips.length)}/${pending!.clips.length}",
          ),
          if (busy) const LinearProgressIndicator(),
          if (!busy)
            Wrap(
              children: [
                TextButton(
                  onPressed: () => run(transcribePending),
                  child: Text(
                    t(
                      'Retry this segment',
                      'फिर कोशिश करें',
                      'पुन्हा प्रयत्न करा',
                    ),
                  ),
                ),
                TextButton(
                  onPressed: () => setState(() {
                    pending = null;
                    widget.onActivity?.call(false);
                    error = '';
                  }),
                  child: Text(
                    t(
                      'Discard recording',
                      'रिकॉर्डिंग हटाएँ',
                      'रेकॉर्डिंग हटवा',
                    ),
                  ),
                ),
              ],
            ),
        ],
        if (recording || !widget.compact)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: Text(
              recording
                  ? permissionHint
                  : t(
                      'Never share an OTP, PIN or password.',
                      'OTP, PIN या पासवर्ड कभी न बताएँ।',
                      'OTP, PIN किंवा पासवर्ड कधीही सांगू नका.',
                    ),
              style: theme.textTheme.bodySmall?.copyWith(
                fontSize: 13,
                color: c.onSurfaceVariant,
                letterSpacing: 0,
              ),
            ),
          ),
        if (error.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 8),
            child: SafarNotice(error, error: true),
          ),
      ],
    );
  }
}
