import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';
import 'package:saathi/core/storage/local_prefs.dart';
import 'package:saathi/core/theme/app_colors.dart';
import 'package:saathi/core/theme/app_spacing.dart';
import 'package:saathi/l10n/app_localizations.dart';
import 'package:saathi/shared/widgets/saathi_button.dart';
import 'package:saathi/shared/widgets/status_badge.dart';
import 'package:speech_to_text/speech_to_text.dart';

/// Opens the modal voice & typed interaction sheet triggered by the central Speak button.
Future<void> showSaathiVoiceSheet(BuildContext context) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    backgroundColor: AppColors.surface,
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(
        top: Radius.circular(AppSpacing.radiusXl),
      ),
    ),
    builder: (ctx) => const _SaathiVoiceSheet(),
  );
}

class _SaathiVoiceSheet extends ConsumerStatefulWidget {
  const _SaathiVoiceSheet();

  @override
  ConsumerState<_SaathiVoiceSheet> createState() => _SaathiVoiceSheetState();
}

class _SaathiVoiceSheetState extends ConsumerState<_SaathiVoiceSheet> {
  final TextEditingController _textController = TextEditingController();
  final SpeechToText _speech = SpeechToText();

  bool _speechAvailable = false;
  bool _isListening = false;
  String? _statusMessage;
  String? _submittedNote;

  @override
  void initState() {
    super.initState();
    _initSpeech();
  }

  Future<void> _initSpeech() async {
    try {
      final available = await _speech.initialize(
        onError: (err) {
          if (!mounted) return;
          setState(() {
            _isListening = false;
            _statusMessage =
                'Voice recognition unavailable (${err.errorMsg}). You can type below.';
          });
        },
        onStatus: (status) {
          if (!mounted) return;
          if (status == 'done' || status == 'notListening') {
            setState(() => _isListening = false);
          }
        },
      );
      if (mounted) {
        setState(() => _speechAvailable = available);
      }
    } catch (_) {
      if (mounted) {
        setState(() {
          _speechAvailable = false;
          _statusMessage =
              'Microphone permission denied or unavailable. Please type below.';
        });
      }
    }
  }

  Future<void> _toggleListening() async {
    if (_isListening) {
      await _speech.stop();
      setState(() => _isListening = false);
      return;
    }

    if (!_speechAvailable) {
      setState(() {
        _statusMessage = 'Microphone not available on this device. Please type your message below.';
      });
      return;
    }

    final lang = ref.read(languageProvider);
    final localeId = switch (lang) {
      SaathiLanguage.hindi => 'hi_IN',
      SaathiLanguage.marathi => 'mr_IN',
      _ => 'en_IN',
    };

    setState(() {
      _isListening = true;
      _statusMessage = 'Listening... Speak clearly (transcript is editable).';
    });

    await _speech.listen(
      listenOptions: SpeechListenOptions(localeId: localeId),
      onResult: (result) {
        if (!mounted) return;
        setState(() {
          _textController.text = result.recognizedWords;
        });
      },
    );
  }

  @override
  void dispose() {
    _speech.stop();
    _textController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final lang = ref.watch(languageProvider);
    final bottomInset = MediaQuery.of(context).viewInsets.bottom;

    return Padding(
      padding: EdgeInsets.fromLTRB(
        AppSpacing.lg,
        AppSpacing.md,
        AppSpacing.lg,
        AppSpacing.xl + bottomInset,
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Center(
            child: Container(
              width: 40,
              height: 4,
              decoration: BoxDecoration(
                color: AppColors.border,
                borderRadius: BorderRadius.circular(2),
              ),
            ),
          ),
          const SizedBox(height: AppSpacing.lg),
          Row(
            children: [
              Expanded(
                child: Text(
                  l10n.speakPromptTitle,
                  style: Theme.of(context).textTheme.headlineSmall,
                ),
              ),
              StatusBadge(label: lang.label, tone: StatusTone.info),
            ],
          ),
          const SizedBox(height: AppSpacing.sm),
          Text(
            'Phase 1 Voice Shell • Raw audio is never stored.',
            style: Theme.of(context).textTheme.labelSmall,
          ),
          const SizedBox(height: AppSpacing.lg),
          Center(
            child: InkWell(
              onTap: _toggleListening,
              borderRadius: BorderRadius.circular(40),
              child: AnimatedContainer(
                duration: const Duration(milliseconds: 220),
                width: 72,
                height: 72,
                decoration: BoxDecoration(
                  color: _isListening
                      ? AppColors.emergency
                      : AppColors.tealAccent,
                  shape: BoxShape.circle,
                  boxShadow: [
                    BoxShadow(
                      color:
                          (_isListening
                                  ? AppColors.emergency
                                  : AppColors.tealAccent)
                              .withValues(alpha: 0.28),
                      blurRadius: _isListening ? 18 : 10,
                      spreadRadius: _isListening ? 4 : 1,
                    ),
                  ],
                ),
                child: Icon(
                  _isListening ? LucideIcons.square : LucideIcons.mic,
                  color: Colors.white,
                  size: 30,
                ),
              ),
            ),
          ),
          if (_statusMessage != null) ...[
            const SizedBox(height: AppSpacing.md),
            Center(
              child: Text(
                _statusMessage!,
                textAlign: TextAlign.center,
                style: Theme.of(context).textTheme.bodyMedium,
              ),
            ),
          ],
          const SizedBox(height: AppSpacing.lg),
          Text(
            l10n.typedInputFallback,
            style: Theme.of(context).textTheme.labelSmall,
          ),
          const SizedBox(height: AppSpacing.sm),
          TextField(
            controller: _textController,
            maxLines: 3,
            decoration: InputDecoration(hintText: l10n.speakPromptHint),
          ),
          if (_submittedNote != null) ...[
            const SizedBox(height: AppSpacing.md),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(AppSpacing.md),
              decoration: BoxDecoration(
                color: AppColors.successBg,
                borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
              ),
              child: Text(
                _submittedNote!,
                style: Theme.of(context).textTheme.bodyMedium
                    ?.copyWith(color: AppColors.success),
              ),
            ),
          ],
          const SizedBox(height: AppSpacing.lg),
          SaathiButton(
            label: 'Continue with Message',
            icon: LucideIcons.send,
            onPressed: () {
              final text = _textController.text.trim();
              if (text.isEmpty) return;
              setState(() {
                _submittedNote =
                    'Captured (${lang.label}): "$text" — AI routing will be enabled in Phase 2–3.';
              });
            },
          ),
        ],
      ),
    );
  }
}
