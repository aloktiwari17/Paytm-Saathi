import 'package:flutter/material.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';
import 'package:saathi/core/theme/app_colors.dart';
import 'package:saathi/core/theme/app_spacing.dart';
import 'package:saathi/l10n/app_localizations.dart';

enum VoiceHeroState { idle, listening, processing }

/// Design B-inspired AI Voice Assistant Hero with aqua waves, concentric rings, and waveform.
class VoiceHeroSection extends StatefulWidget {
  const VoiceHeroSection({
    super.key,
    required this.onTapMic,
    this.voiceState = VoiceHeroState.idle,
  });

  final VoidCallback onTapMic;
  final VoiceHeroState voiceState;

  @override
  State<VoiceHeroSection> createState() => _VoiceHeroSectionState();
}

class _VoiceHeroSectionState extends State<VoiceHeroSection>
    with SingleTickerProviderStateMixin {
  late final AnimationController _pulseController;

  @override
  void initState() {
    super.initState();
    _pulseController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1400),
    );
    _syncAnimation();
  }

  @override
  void didUpdateWidget(covariant VoiceHeroSection oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.voiceState != widget.voiceState) {
      _syncAnimation();
    }
  }

  void _syncAnimation() {
    if (widget.voiceState == VoiceHeroState.listening ||
        widget.voiceState == VoiceHeroState.processing) {
      _pulseController.repeat(reverse: true);
    } else {
      _pulseController.stop();
      _pulseController.value = 0;
    }
  }

  @override
  void dispose() {
    _pulseController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final disableAnimations = MediaQuery.disableAnimationsOf(context);
    final isActive = widget.voiceState != VoiceHeroState.idle;

    final stateLabel = switch (widget.voiceState) {
      VoiceHeroState.idle => l10n.voiceStateIdle,
      VoiceHeroState.listening => l10n.voiceStateListening,
      VoiceHeroState.processing => l10n.voiceStateProcessing,
    };

    return Container(
      width: double.infinity,
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [Color(0xFFE0F5F4), Color(0xFFF1FAFA)],
        ),
        borderRadius: BorderRadius.circular(AppSpacing.radiusXl),
        border: Border.all(color: AppColors.tealAccent.withValues(alpha: 0.14)),
      ),
      clipBehavior: Clip.antiAlias,
      child: Stack(
        children: [
          Positioned.fill(child: CustomPaint(painter: _AquaWavePainter())),
          Padding(
            padding: const EdgeInsets.symmetric(
              horizontal: AppSpacing.lg,
              vertical: AppSpacing.lg,
            ),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                // Waveform + Concentric Mic
                FittedBox(
                  fit: BoxFit.scaleDown,
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      _WaveformBars(active: isActive, mirrored: true),
                      const SizedBox(width: AppSpacing.md),
                      AnimatedBuilder(
                        animation: _pulseController,
                        builder: (context, child) {
                          final scale = (isActive && !disableAnimations)
                              ? 1.0 + (_pulseController.value * 0.08)
                              : 1.0;
                          return Transform.scale(scale: scale, child: child);
                        },
                        child: Material(
                          color: Colors.transparent,
                          shape: const CircleBorder(),
                          child: InkWell(
                            onTap: widget.onTapMic,
                            customBorder: const CircleBorder(),
                            child: Container(
                              width: 108,
                              height: 108,
                              decoration: BoxDecoration(
                                shape: BoxShape.circle,
                                color: AppColors.tealAccent.withValues(
                                  alpha: 0.12,
                                ),
                              ),
                              child: Center(
                                child: Container(
                                  width: 88,
                                  height: 88,
                                  decoration: BoxDecoration(
                                    shape: BoxShape.circle,
                                    color: AppColors.tealAccent.withValues(
                                      alpha: 0.22,
                                    ),
                                  ),
                                  child: Center(
                                    child: Container(
                                      width: 68,
                                      height: 68,
                                      decoration: BoxDecoration(
                                        shape: BoxShape.circle,
                                        gradient: LinearGradient(
                                          begin: Alignment.topLeft,
                                          end: Alignment.bottomRight,
                                          colors:
                                              widget.voiceState ==
                                                  VoiceHeroState.listening
                                              ? [
                                                  AppColors.emergency,
                                                  const Color(0xFFDC2626),
                                                ]
                                              : [
                                                  const Color(0xFF0F766E),
                                                  AppColors.tealAccent,
                                                ],
                                        ),
                                        boxShadow: [
                                          BoxShadow(
                                            color: AppColors.tealAccent
                                                .withValues(alpha: 0.32),
                                            blurRadius: 16,
                                            offset: const Offset(0, 6),
                                          ),
                                        ],
                                      ),
                                      child: Icon(
                                        widget.voiceState ==
                                                VoiceHeroState.processing
                                            ? LucideIcons.loader
                                            : LucideIcons.mic,
                                        color: Colors.white,
                                        size: 30,
                                      ),
                                    ),
                                  ),
                                ),
                              ),
                            ),
                          ),
                        ),
                      ),
                      const SizedBox(width: AppSpacing.md),
                      _WaveformBars(active: isActive, mirrored: false),
                    ],
                  ),
                ),
                const SizedBox(height: AppSpacing.md),
                // "Speak or type" pill button
                Material(
                  color: AppColors.surface,
                  borderRadius: BorderRadius.circular(AppSpacing.radiusXl),
                  elevation: 1,
                  shadowColor: AppColors.primaryNavy.withValues(alpha: 0.12),
                  child: InkWell(
                    onTap: widget.onTapMic,
                    borderRadius: BorderRadius.circular(AppSpacing.radiusXl),
                    child: Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 20,
                        vertical: 10,
                      ),
                      decoration: BoxDecoration(
                        borderRadius: BorderRadius.circular(
                          AppSpacing.radiusXl,
                        ),
                        border: Border.all(
                          color: AppColors.tealAccent.withValues(alpha: 0.25),
                        ),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          const Icon(
                            LucideIcons.messageSquareText,
                            size: 16,
                            color: AppColors.tealAccent,
                          ),
                          const SizedBox(width: AppSpacing.sm),
                          Flexible(
                            child: Text(
                              l10n.speakOrType,
                              overflow: TextOverflow.ellipsis,
                              style: Theme.of(context).textTheme.titleMedium
                                  ?.copyWith(
                                    color: AppColors.primaryNavy,
                                    fontSize: 15,
                                  ),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  stateLabel,
                  style: Theme.of(context).textTheme.labelSmall?.copyWith(
                    color: isActive
                        ? AppColors.tealAccent
                        : AppColors.textSecondary,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _WaveformBars extends StatelessWidget {
  const _WaveformBars({required this.active, required this.mirrored});

  final bool active;
  final bool mirrored;

  @override
  Widget build(BuildContext context) {
    final heights = mirrored
        ? const [10.0, 18.0, 28.0, 16.0, 24.0, 12.0]
        : const [12.0, 24.0, 16.0, 28.0, 18.0, 10.0];

    return Row(
      mainAxisSize: MainAxisSize.min,
      children: List.generate(heights.length, (i) {
        return Container(
          margin: const EdgeInsets.symmetric(horizontal: 2),
          width: 3,
          height: heights[i],
          decoration: BoxDecoration(
            color: AppColors.tealAccent.withValues(alpha: active ? 0.8 : 0.35),
            borderRadius: BorderRadius.circular(2),
          ),
        );
      }),
    );
  }
}

class _AquaWavePainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final paint1 = Paint()
      ..color = AppColors.tealAccent.withValues(alpha: 0.08)
      ..style = PaintingStyle.fill;

    final path1 = Path()
      ..moveTo(0, size.height * 0.72)
      ..quadraticBezierTo(
        size.width * 0.25,
        size.height * 0.56,
        size.width * 0.55,
        size.height * 0.74,
      )
      ..quadraticBezierTo(
        size.width * 0.82,
        size.height * 0.88,
        size.width,
        size.height * 0.68,
      )
      ..lineTo(size.width, size.height)
      ..lineTo(0, size.height)
      ..close();

    canvas.drawPath(path1, paint1);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
