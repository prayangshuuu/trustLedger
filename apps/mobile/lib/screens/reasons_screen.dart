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
              if (summary.isNotEmpty) Text(summary, style: const TextStyle(fontSize: TType.body, height: 1.5)),
              if (state.aiAvailable)
                Align(
                  alignment: Alignment.centerLeft,
                  child: Padding(
                    padding: const EdgeInsets.only(top: TSpace.md),
                    child: OutlinedButton(
                      key: const Key('ask_ai'),
                      onPressed: () => context.push(Routes.assistant),
                      child: Text(state.t('assistant_ask_score')),
                    ),
                  ),
                ),
              if (good.isNotEmpty) SectionHeader(state.t('helped')),
              if (good.isNotEmpty)
                Sheet(
                  children: [for (final r in good) _ReasonRow(reason: r, good: true, lang: state.lang)],
                ),
              if (bad.isNotEmpty) SectionHeader(state.t('improve')),
              if (bad.isNotEmpty)
                Sheet(
                  children: [for (final r in bad) _ReasonRow(reason: r, good: false, lang: state.lang)],
                ),
              if (tips.isNotEmpty) SectionHeader(state.t('tips')),
              if (tips.isNotEmpty)
                Sheet(
                  children: [
                    for (final tip in tips)
                      ListTile(
                        leading: const Icon(Icons.lightbulb_outline, color: TColor.warn),
                        title: Text(tipText(tip, state.lang)),
                        subtitle: tip['source'] == null
                            ? null
                            : Text(
                                '${state.t('source')}: ${sourceTitle((tip['source'] as Map)['title'] as String, state.lang)}',
                              ),
                      ),
                  ],
                ),
              if ((result['data_quality'] ?? d['data_quality'] ?? state.lastDataQuality) != null) ...[
                SectionHeader(state.t('data_quality_title')),
                Builder(
                  builder: (context) {
                    final dq =
                        (result['data_quality'] ?? d['data_quality'] ?? state.lastDataQuality) as Map<String, dynamic>;
                    final conf = ((dq['confidence'] as num? ?? 1.0) * 100).round();
                    final months = dq['months_covered'] ?? 0;
                    final notesEn = dq['notes_en'] as List? ?? [];
                    final notes = en && notesEn.isNotEmpty
                        ? notesEn.cast<String>()
                        : (dq['notes_bn'] as List? ?? []).cast<String>().map(bnText);
                    return Card(
                      key: const Key('data_quality_card'),
                      child: Padding(
                        padding: const EdgeInsets.symmetric(vertical: TSpace.sm),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                const Icon(Icons.shield_outlined, color: TColor.ink),
                                const SizedBox(width: TSpace.xs),
                                Expanded(
                                  child: Text(
                                    '${state.t('data_confidence')}: ${num2(conf, state.lang)}%',
                                    style: const TextStyle(fontWeight: TFont.semibold),
                                  ),
                                ),
                                Text(
                                  '${num2(months, state.lang)} ${state.t('months')}',
                                  style: const TextStyle(color: TColor.lightTextMuted, fontSize: TType.caption),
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
                                    const Text(
                                      '• ',
                                      style: TextStyle(color: TColor.ink, fontWeight: FontWeight.bold),
                                    ),
                                    Expanded(
                                      child: Text(note, style: const TextStyle(fontSize: TType.bodySmall)),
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
              if (status == 'needs_review') _Notice(state.t('review'), TColor.marigold),
              if (status == 'rejected' || status == 'blocked') ...[
                _Notice(state.t('rejected'), TColor.warn),
                if (state.applicationId != null) _AskPerson(state: state),
              ],
            ],
          ),
          bottom: status == 'approved'
              ? FilledButton(
                  key: const Key('see_offer'),
                  onPressed: () => context.push(Routes.loan),
                  child: Text(state.t(state.isSampleBorrower ? 'see_offer' : 'view_assessment')),
                )
              : OutlinedButton(
                  onPressed: () => context.go(state.hasAccount ? Routes.dashboard : Routes.home),
                  child: Text(state.t('home')),
                ),
        );
      },
    );
  }
}

/// The way to question a decline: sends the case to the loan officer's queue.
class _AskPerson extends StatefulWidget {
  const _AskPerson({required this.state});

  final AppState state;

  @override
  State<_AskPerson> createState() => _AskPersonState();
}

class _AskPersonState extends State<_AskPerson> {
  bool _busy = false;
  bool _asked = false;

  Future<void> _ask() async {
    final s = widget.state;
    setState(() => _busy = true);
    try {
      await s.api.requestReview(s.applicationId!);
      _asked = true;
    } catch (e) {
      if (mounted) showError(context, s, e, onRetry: _ask);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.state;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SizedBox(height: TSpace.md),
        Text(s.t(_asked ? 'asked_person' : 'ask_person_note')),
        if (!_asked)
          Padding(
            padding: const EdgeInsets.only(top: TSpace.sm),
            child: OutlinedButton(
              key: const Key('ask_person'),
              onPressed: _busy ? null : _ask,
              child: Text(s.t('ask_person')),
            ),
          ),
      ],
    );
  }
}

class _ReasonRow extends StatelessWidget {
  const _ReasonRow({required this.reason, required this.good, required this.lang});

  final Map<String, dynamic> reason;
  final bool good;
  final String lang;

  @override
  Widget build(BuildContext context) => ListTile(
    key: Key('reason_${reason['feature']}'),
    leading: Icon(
      good ? Icons.check_circle_rounded : Icons.warning_amber_rounded,
      color: good ? TColor.good : TColor.warn,
      semanticLabel: good ? 'helped' : 'to improve',
    ),
    title: Text(reasonText(reason, lang)),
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
