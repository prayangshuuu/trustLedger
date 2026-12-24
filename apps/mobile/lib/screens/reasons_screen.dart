import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../design/theme.dart';
import '../l10n.dart';
import '../router.dart';
import '../state/app_state.dart';
import '../widgets/common.dart';
import 'scaffold.dart';

class ReasonsScreen extends StatelessWidget {
  const ReasonsScreen({super.key, required this.state});

  final AppState state;

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: state,
      builder: (context, _) {
        final result = state.result;
        final d = state.decision;
        if (result == null || d == null) return const SizedBox.shrink();
        final reasons = (d['reasons'] as List).cast<Map<String, dynamic>>();
        final good = reasons.where((r) => r['kind'] == 'good');
        final bad = reasons.where((r) => r['kind'] == 'bad');
        final tips = (result['grounded_tips'] as List? ?? []).cast<Map<String, dynamic>>();
        final status = result['status'] as String;
        final en = state.lang == 'en';
        String names(Iterable<Map<String, dynamic>> rows) =>
            rows.map((r) => reasonText(r, 'en').toLowerCase()).join(', ');
        final summary = en
            ? [
                '${state.t('summary_score')} ${d['score']}.',
                if (good.isNotEmpty) '${state.t('helped')}: ${names(good)}.',
                if (bad.isNotEmpty) '${state.t('improve')}: ${names(bad)}.',
              ].join(' ')
            : bnText(result['summary_bn'] as String? ?? '');
        return TLScaffold(
          state: state,
          title: state.t('why'),
          body: ListView(
            padding: const EdgeInsets.all(TSpace.lg),
            children: [
              if (summary.isNotEmpty)
                Card(
                  color: TColor.navy,
                  child: Padding(
                    padding: const EdgeInsets.all(TSpace.lg),
                    child: Text(
                      summary,
                      style: const TextStyle(color: TColor.lightOnBrand, fontSize: TType.body),
                    ),
                  ),
                ),
              if (good.isNotEmpty) SectionHeader(state.t('helped')),
              for (final r in good) _ReasonCard(reason: r, good: true, lang: state.lang),
              if (bad.isNotEmpty) SectionHeader(state.t('improve')),
              for (final r in bad) _ReasonCard(reason: r, good: false, lang: state.lang),
              if (tips.isNotEmpty) SectionHeader(state.t('tips')),
              for (final tip in tips)
                Card(
                  child: ListTile(
                    leading: const Icon(Icons.lightbulb_outline, color: TColor.gold),
                    title: Text(tipText(tip, state.lang)),
                    subtitle: tip['source'] == null
                        ? null
                        : Text(
                            '${state.t('source')}: ${sourceTitle((tip['source'] as Map)['title'] as String, state.lang)}',
                            style: const TextStyle(fontSize: TType.caption),
                          ),
                  ),
                ),
              if ((result['data_quality'] ?? d['data_quality'] ?? state.lastDataQuality) != null) ...[
                SectionHeader(state.t('data_quality_title')),
                Builder(
                  builder: (context) {
                    final dq = (result['data_quality'] ?? d['data_quality'] ?? state.lastDataQuality)
                        as Map<String, dynamic>;
                    final conf = ((dq['confidence'] as num? ?? 1.0) * 100).round();
                    final months = dq['months_covered'] ?? 0;
                    final notesEn = dq['notes_en'] as List? ?? [];
                    final notes = en && notesEn.isNotEmpty
                        ? notesEn.cast<String>()
                        : (dq['notes_bn'] as List? ?? []).cast<String>().map(bnText);
                    return Card(
                      key: const Key('data_quality_card'),
                      child: Padding(
                        padding: const EdgeInsets.all(TSpace.md),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                const Icon(Icons.shield_outlined, color: TColor.teal),
                                const SizedBox(width: TSpace.xs),
                                Expanded(
                                  child: Text(
                                    '${state.t('data_confidence')}: ${num2(conf, state.lang)}%',
                                    style: const TextStyle(fontWeight: TFont.bold),
                                  ),
                                ),
                                Text(
                                  '${num2(months, state.lang)} ${state.t('months')}',
                                  style: const TextStyle(
                                    color: TColor.lightTextMuted,
                                    fontSize: TType.caption,
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: TSpace.sm),
                            for (final note in notes.toSet())
                              Padding(
                                padding: const EdgeInsets.only(top: 4.0),
                                child: Row(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    const Text('• ', style: TextStyle(color: TColor.teal, fontWeight: FontWeight.bold)),
                                    Expanded(
                                      child: Text(
                                        note,
                                        style: const TextStyle(fontSize: TType.bodySmall),
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                          ],
                        ),
                      ),
                    );
                  },
                ),
              ],
              if (status == 'needs_review') _Notice(state.t('review'), TColor.gold),
              if (status == 'rejected' || status == 'blocked') _Notice(state.t('rejected'), TColor.warn),
            ],
          ),
          bottom: status == 'approved'
              ? FilledButton(
                  key: const Key('see_offer'),
                  onPressed: () => context.push(Routes.loan),
                  child: Text(state.t('see_offer')),
                )
              : OutlinedButton(onPressed: () => context.go(Routes.home), child: Text(state.t('home'))),
        );
      },
    );
  }
}

class _ReasonCard extends StatelessWidget {
  const _ReasonCard({required this.reason, required this.good, required this.lang});

  final Map<String, dynamic> reason;
  final bool good;
  final String lang;

  @override
  Widget build(BuildContext context) => Card(
    key: Key('reason_${reason['feature']}'),
    color: (good ? TColor.good : TColor.warn).withValues(alpha: 0.08),
    child: ListTile(
      leading: Icon(
        good ? Icons.check_circle_rounded : Icons.warning_amber_rounded,
        color: good ? TColor.good : TColor.warn,
        size: 30,
        semanticLabel: good ? 'helped' : 'to improve',
      ),
      title: Text(
        reasonText(reason, lang),
        style: const TextStyle(fontWeight: TFont.semibold),
      ),
    ),
  );
}

class _Notice extends StatelessWidget {
  const _Notice(this.text, this.color);

  final String text;
  final Color color;

  @override
  Widget build(BuildContext context) => Card(
    color: color.withValues(alpha: 0.12),
    child: Padding(
      padding: const EdgeInsets.all(TSpace.lg),
      child: Text(text, style: const TextStyle(fontSize: TType.body)),
    ),
  );
}
