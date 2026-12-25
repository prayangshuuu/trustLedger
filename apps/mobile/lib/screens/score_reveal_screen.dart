import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../design/theme.dart';
import '../l10n.dart';
import '../router.dart';
import '../state/app_state.dart';
import '../widgets/common.dart';
import '../widgets/score_meter.dart';
import 'scaffold.dart';

class ScoreRevealScreen extends StatelessWidget {
  const ScoreRevealScreen({super.key, required this.state});

  final AppState state;

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: state,
      builder: (context, _) {
        final d = state.decision;
        if (d == null) return const SizedBox.shrink();
        final band = d['band'] as String;
        return TLScaffold(
          state: state,
          title: state.t('your_score'),
          body: ListView(
            padding: const EdgeInsets.all(TSpace.lg),
            children: [
              Card(
                key: const Key('band_chip'),
                child: Padding(
                  padding: const EdgeInsets.symmetric(vertical: TSpace.xl),
                  child: ScoreMeter(
                    score: d['score'] as int,
                    label: state.t('band_$band'),
                    color: bandColor(band),
                    lang: state.lang,
                  ),
                ),
              ),
              Sheet(
                children: [
                  _Fact(
                    label: state.t('decision'),
                    value: state.t(
                      state.result!['status'] == 'approved' && !state.isSampleBorrower
                          ? 'assessment_eligible'
                          : 'status_${state.result!['status']}',
                    ),
                    color: state.result!['status'] == 'approved' ? TColor.good : TColor.warn,
                  ),
                  _Fact(label: state.t('requested_amount'), value: money(state.amount, state.lang)),
                ],
              ),
            ],
          ),
          bottom: FilledButton(
            key: const Key('see_reasons'),
            onPressed: () => context.push(Routes.reasons),
            child: Text(state.t('why')),
          ),
        );
      },
    );
  }
}

class _Fact extends StatelessWidget {
  const _Fact({required this.label, required this.value, this.color = TColor.ink});

  final String label;
  final String value;
  final Color color;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: TSpace.lg),
    child: Row(
      children: [
        Expanded(
          child: Text(label, style: const TextStyle(color: TColor.lightTextMuted)),
        ),
        Text(
          value,
          style: TextStyle(fontWeight: TFont.semibold, color: color),
        ),
      ],
    ),
  );
}
