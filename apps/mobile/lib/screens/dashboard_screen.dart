import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../design/theme.dart';
import '../l10n.dart';
import '../router.dart';
import '../state/app_state.dart';
import '../widgets/common.dart';
import '../widgets/score_meter.dart';
import 'account_screen.dart' show ProfileFields;
import 'scaffold.dart';

String bandOf(int score) => score >= 750
    ? 'Excellent'
    : score >= 650
    ? 'Good'
    : score >= 550
    ? 'Fair'
    : 'Building';

/// Largest e-loan a bank may offer in Bangladesh; the server refuses more.
const maxLoan = 50000;

/// Home of a signed-in borrower: latest score, applications and profile.
class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key, required this.state});

  final AppState state;

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  final _amount = TextEditingController(text: '15000');
  final _existing = TextEditingController(text: '0');
  List<Map<String, dynamic>>? _rows;
  Map<String, String>? _profile;
  Object? _failed;
  bool _busy = false;

  AppState get s => widget.state;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _amount.dispose();
    _existing.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    try {
      final (rows, profile) = await (s.api.applications(), s.api.profile()).wait;
      if (!mounted) return;
      setState(() {
        _rows = rows;
        _profile = profile.cast<String, String>();
        _failed = null;
      });
    } catch (e) {
      if (mounted) setState(() => _failed = e);
    }
  }

  Future<void> _run(Future<void> Function() work) async {
    setState(() => _busy = true);
    try {
      await work();
    } catch (e) {
      if (mounted) showError(context, s, e);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  /// The pages of an application open over the dashboard, which reloads when they close.
  Future<void> _open(String route) async {
    await context.push(route);
    if (mounted) await _load();
  }

  Future<void> _start() => _run(() async {
    final draft = await s.api.createDraft(int.parse(_amount.text), int.parse(_existing.text));
    s.startApplication(draft['id'] as String, (draft['amount_bdt'] as num).toDouble());
    if (mounted) await _open(Routes.consent);
  });

  Future<void> _resume(Map<String, dynamic> row) async {
    s.startApplication(row['id'] as String, (row['amount_bdt'] as num).toDouble());
    await _open(Routes.consent);
  }

  Future<void> _view(Map<String, dynamic> row, String route) => _run(() async {
    await s.restoreDecision({
      'decision_id': row['decision_id'],
      'application_id': row['id'],
      'score': row['score'],
      'status': row['status'],
      'amount_bdt': row['amount_bdt'],
    });
    if (mounted) await _open(route);
  });

  Future<void> _edit(Map<String, dynamic> row) async {
    final field = TextEditingController(text: '${(row['amount_bdt'] as num).round()}');
    final amount = await showDialog<int>(
      context: context,
      builder: (dialog) => AlertDialog(
        title: Text(s.t('edit_draft')),
        content: TextField(
          controller: field,
          keyboardType: TextInputType.number,
          decoration: InputDecoration(labelText: s.t('amount'), helperText: s.t('amount_limit')),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialog), child: Text(s.t('cancel'))),
          TextButton(onPressed: () => Navigator.pop(dialog, int.tryParse(field.text)), child: Text(s.t('save'))),
        ],
      ),
    );
    if (amount == null || amount < 1 || amount > maxLoan) return;
    await _run(() async {
      await s.api.updateDraft(row['id'] as String, amount);
      await _load();
    });
  }

  Future<void> _delete(Map<String, dynamic> row) async {
    final sure = await showDialog<bool>(
      context: context,
      builder: (dialog) => AlertDialog(
        title: Text(s.t('delete_draft')),
        content: Text(s.t('delete_draft_note')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialog), child: Text(s.t('cancel'))),
          TextButton(
            onPressed: () => Navigator.pop(dialog, true),
            child: Text(s.t('delete'), style: const TextStyle(color: TColor.bad)),
          ),
        ],
      ),
    );
    if (sure != true) return;
    await _run(() async {
      await s.api.deleteDraft(row['id'] as String);
      await _load();
    });
  }

  Widget _row(Map<String, dynamic> row) {
    final status = row['status'] as String;
    final eligible = status == 'approved' && !s.isSampleBorrower;
    return ListTile(
      key: Key('application_${row['id']}'),
      title: Text(money(row['amount_bdt'] as num, s.lang)),
      subtitle: Text(
        '${readDate(row['created_at'], s.lang)}, ${s.t(eligible ? 'assessment_eligible' : 'status_$status')}',
      ),
      trailing: status == 'draft'
          ? Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextButton(onPressed: _busy ? null : () => _resume(row), child: Text(s.t('resume'))),
                PopupMenuButton<void>(
                  enabled: !_busy,
                  itemBuilder: (_) => [
                    PopupMenuItem(onTap: () => _edit(row), child: Text(s.t('edit'))),
                    PopupMenuItem(onTap: () => _delete(row), child: Text(s.t('delete'))),
                  ],
                ),
              ],
            )
          : row['decision_id'] == null
          ? null
          : TextButton(onPressed: _busy ? null : () => _view(row, Routes.score), child: Text(s.t('view_score'))),
    );
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: s,
    builder: (context, _) {
      final rows = _rows;
      final latest = rows?.where((r) => r['score'] != null && r['decision_id'] != null).firstOrNull;
      final amount = int.tryParse(_amount.text) ?? 0;
      final existing = int.tryParse(_existing.text) ?? -1;
      return TLScaffold(
        state: s,
        title: s.t('my_dashboard'),
        body: RefreshIndicator(
          onRefresh: _load,
          child: ListView(
            padding: const EdgeInsets.all(TSpace.lg),
            children: [
              if (_failed != null) ...[
                Text(s.t('no_connection'), style: const TextStyle(color: TColor.warn)),
                TextButton(onPressed: _load, child: Text(s.t('retry'))),
              ] else if (rows == null)
                const LinearProgressIndicator(),
              if (latest != null) ...[
                Text(s.t('latest_score'), style: const TextStyle(color: TColor.lightTextMuted)),
                const SizedBox(height: TSpace.sm),
                ScoreMeter(
                  score: latest['score'] as int,
                  label: s.t('band_${bandOf(latest['score'] as int)}'),
                  color: bandColor(bandOf(latest['score'] as int)),
                  lang: s.lang,
                  compact: true,
                ),
                const SizedBox(height: TSpace.sm),
                Wrap(
                  spacing: TSpace.sm,
                  runSpacing: TSpace.sm,
                  children: [
                    OutlinedButton(
                      key: const Key('latest_reasons'),
                      onPressed: _busy ? null : () => _view(latest, Routes.reasons),
                      child: Text(s.t('why')),
                    ),
                    if (s.aiAvailable)
                      OutlinedButton(
                        key: const Key('open_assistant'),
                        onPressed: () => context.push(Routes.assistant),
                        child: Text(s.t('assistant_title')),
                      ),
                  ],
                ),
              ],
              SectionHeader(s.t('new_application')),
              const SizedBox(height: TSpace.xs),
              const SizedBox(height: TSpace.sm),
              TextField(
                key: const Key('new_amount'),
                controller: _amount,
                keyboardType: TextInputType.number,
                decoration: InputDecoration(labelText: s.t('amount'), helperText: s.t('amount_limit')),
                onChanged: (_) => setState(() {}),
              ),
              const SizedBox(height: TSpace.md),
              TextField(
                key: const Key('existing_loans'),
                controller: _existing,
                keyboardType: TextInputType.number,
                decoration: InputDecoration(labelText: s.t('existing_loans'), helperText: s.t('existing_hint')),
                onChanged: (_) => setState(() {}),
              ),
              const SizedBox(height: TSpace.md),
              FilledButton(
                key: const Key('new_application'),
                onPressed: _busy || amount < 1 || amount > maxLoan || existing < 0 || existing > 1000000
                    ? null
                    : _start,
                child: Text(s.t('continue')),
              ),
              if (rows != null) ...[
                SectionHeader(s.t('applications')),
                if (rows.isEmpty)
                  Text(s.t('no_applications'), style: const TextStyle(color: TColor.lightTextMuted))
                else
                  Sheet(children: [for (final row in rows) _row(row)]),
              ],
              if (_profile != null) ...[
                SectionHeader(s.t('profile_title')),
                ProfileFields(state: s, profile: _profile!, onChanged: () => setState(() {})),
                const SizedBox(height: TSpace.md),
                OutlinedButton(
                  key: const Key('save_profile'),
                  onPressed: _busy
                      ? null
                      : () => _run(() async {
                          await s.api.saveProfile(_profile!);
                          if (context.mounted) {
                            ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(s.t('profile_saved'))));
                          }
                        }),
                  child: Text(s.t('save')),
                ),
              ],
              const SizedBox(height: TSpace.xl),
              TextButton(
                key: const Key('sign_out'),
                onPressed: () {
                  s.signOut();
                  context.go(Routes.home);
                },
                child: Text(s.t('sign_out')),
              ),
            ],
          ),
        ),
      );
    },
  );
}
