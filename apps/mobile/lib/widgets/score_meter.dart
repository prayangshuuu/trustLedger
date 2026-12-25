import 'package:flutter/material.dart';

import '../design/theme.dart';
import '../l10n.dart';

/// Animated 300-900 score with a bar in the band's colour.
/// The animation is skipped when the user asked the system to reduce motion.
class ScoreMeter extends StatelessWidget {
  const ScoreMeter({
    super.key,
    required this.score,
    required this.label,
    this.color = TColor.ink,
    this.lang = 'en',
    this.compact = false,
    this.duration = const Duration(milliseconds: TMotion.scoreReveal),
  });

  final int score;
  final String label;
  final Color color;
  final String lang;

  /// Smaller version for the example on the welcome page.
  final bool compact;
  final Duration duration;

  @override
  Widget build(BuildContext context) {
    final reduce = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
    final target = score.toDouble().clamp(300.0, 900.0);
    const muted = TextStyle(color: TColor.lightTextMuted, fontSize: TType.bodySmall);
    return Semantics(
      label: '$score, $label',
      excludeSemantics: true,
      child: TweenAnimationBuilder<double>(
        tween: Tween(begin: reduce ? target : 300, end: target),
        duration: reduce ? Duration.zero : duration,
        curve: Curves.easeOutCubic,
        builder: (context, value, _) => Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                Expanded(
                  child: FittedBox(
                    fit: BoxFit.scaleDown,
                    alignment: Alignment.bottomLeft,
                    child: Text(
                      num2(value.round(), lang),
                      key: compact ? null : const Key('score_value'),
                      style: TextStyle(
                        fontSize: compact ? TType.display : 96,
                        fontWeight: TFont.semibold,
                        color: TColor.ink,
                        height: 1,
                      ),
                    ),
                  ),
                ),
                const SizedBox(width: TSpace.md),
                Text(
                  label,
                  style: TextStyle(fontSize: TType.titleSmall, fontWeight: TFont.semibold, color: color),
                ),
              ],
            ),
            const SizedBox(height: TSpace.lg),
            LinearProgressIndicator(
              value: (value - 300) / 600,
              minHeight: 6,
              borderRadius: BorderRadius.circular(3),
              color: color,
              backgroundColor: TColor.lightTrack,
            ),
            const SizedBox(height: TSpace.xs),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(num2(300, lang), style: muted),
                Text(num2(900, lang), style: muted),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
