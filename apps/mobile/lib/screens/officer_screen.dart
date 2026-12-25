import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../api/api_client.dart';
import '../design/theme.dart';
import '../l10n.dart';
import '../state/app_state.dart';
import '../widgets/common.dart';
import 'scaffold.dart';

/// The loan officer's side: the queue, the evidence behind a case and review notes.
class OfficerScreen extends StatefulWidget {
  const OfficerScreen({super.key, required this.state});

  final AppState state;

  @override
  State<OfficerScreen> createState() => _OfficerScreenState();
}

class _OfficerScreenState extends State<OfficerScreen> {
  final _username = TextEditingController();
  final _password = TextEditingController();
  List<Map<String, dynamic>>? _rows;
  bool _waiting = false;
  bool _busy = false;
  bool _asked = false;
  String? _error;

  AppState get s => widget.state;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_asked) return;
    _asked = true;
    if (s.officer != null) {
      _load();
    } else if (GoRouterState.of(context).uri.queryParameters['sample'] == '1') {
      _signIn(s.staff.demoLogin);
    }
  }

  @override
  void dispose() {
    _username.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _signIn(Future<Map<String, dynamic>> Function() open) => _run(() async {
    s.officer = await open();
    _password.clear();
    await _load();
  });

  Future<void> _load() => _run(() async {
    final rows = await s.staff.cases(waiting: _waiting);
    if (mounted) setState(() => _rows = rows);
  });

  Future<void> _run(Future<void> Function() work) async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await work();
    } on ApiException catch (e) {
      if (e.status == 401 && s.officer != null) s.officer = null;
      _error = e.status == 401 ? 'login_invalid' : e.l10nKey;
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _signOut() async {
    await s.staff.logout().catchError((_) {});
    s.officer = null;
    if (mounted) context.canPop() ? context.pop() : context.go('/');
  }

  List<Widget> _login() => [
    TextField(
      key: const Key('staff_username'),
      controller: _username,
      autocorrect: false,
      decoration: InputDecoration(labelText: s.t('username')),
    ),
    const SizedBox(height: TSpace.md),
    TextField(
      key: const Key('staff_password'),
      controller: _password,
      obscureText: true,
      decoration: InputDecoration(labelText: s.t('password')),
    ),
    const SizedBox(height: TSpace.lg),
    FilledButton(
      onPressed: _busy ? null : () => _signIn(() => s.staff.login(_username.text.trim(), _password.text)),
      child: Text(s.t('sign_in')),
    ),
    if (s.demoStaff) ...[
      const SizedBox(height: TSpace.sm),
      OutlinedButton(
        key: const Key('demo_officer'),
        onPressed: _busy ? null : () => _signIn(s.staff.demoLogin),
        child: Text(s.t('demo_officer_enter')),
      ),
    ],
  ];

  List<Widget> _queue() => [
    if (s.officer!['role'] == 'demo') Text(s.t('staff_note'), style: const TextStyle(color: TColor.lightTextMuted)),
    SwitchListTile(
      key: const Key('only_waiting'),
      title: Text(s.t('only_waiting')),
      value: _waiting,
      onChanged: (on) {
        _waiting = on;
        _load();
      },
    ),
    if (_rows != null && _rows!.isEmpty) Text(s.t('case_none')),
    if (_rows != null)
      Sheet(
        children: [
          for (final row in _rows!)
            ListTile(
              key: Key('case_${row['id']}'),
              title: Text(money(row['amount_bdt'] as num, s.lang)),
              subtitle: Text(
                [
                  readDate(row['created_at'], s.lang),
                  if (row['score'] != null) '${s.t('score_word')} ${num2(row['score'] as int, s.lang)}',
                  s.t('status_${row['status']}'),
                ].join(', '),
                style: TextStyle(color: row['status'] == 'needs_review' ? TColor.warn : null),
              ),
              trailing: const Icon(Icons.arrow_forward, color: TColor.ink),
              onTap: () => Navigator.of(context).push(
                MaterialPageRoute<void>(
                  builder: (_) => CaseScreen(state: s, row: row),
                ),
              ),
            ),
        ],
      ),
    const SizedBox(height: TSpace.lg),
    TextButton(key: const Key('staff_sign_out'), onPressed: _signOut, child: Text(s.t('sign_out'))),
  ];

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: s,
    builder: (context, _) => TLScaffold(
      state: s,
      title: s.t('demo_officer'),
      body: ListView(
        padding: const EdgeInsets.all(TSpace.lg),
        children: [
          if (_busy) const LinearProgressIndicator(),
          if (_error != null)
            Padding(
              padding: const EdgeInsets.only(bottom: TSpace.md),
              child: Text(s.t(_error!), style: const TextStyle(color: TColor.bad)),
            ),
          ...(s.officer == null ? _login() : _queue()),
        ],
      ),
    ),
  );
}

class CaseScreen extends StatefulWidget {
  const CaseScreen({super.key, required this.state, required this.row});

  final AppState state;
  final Map<String, dynamic> row;

  @override
  State<CaseScreen> createState() => _CaseScreenState();
}

class _CaseScreenState extends State<CaseScreen> {
  final _note = TextEditingController();
  String _outcome = 'in_review';
  Map<String, dynamic>? _evidence;
  List<Map<String, dynamic>>? _reviews;
  Map<String, dynamic>? _brief;
  bool _reading = false;
  bool _saving = false;

  AppState get s => widget.state;
  String get _id => widget.row['id'] as String;
  bool get _canReview => (s.officer?['permissions'] as List? ?? []).contains('applications:review');

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _note.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    try {
      final evidence = widget.row['score'] == null ? null : await s.staff.evidence(_id);
      final reviews = await s.staff.reviews(_id);
      if (!mounted) return;
      setState(() {
        _evidence = evidence;
        _reviews = reviews;
      });
    } catch (e) {
      if (mounted) showError(context, s, e, onRetry: _load);
    }
  }

  Future<void> _readBrief() async {
    setState(() => _reading = true);
    try {
      final brief = await s.staff.brief(_id);
      if (mounted) setState(() => _brief = brief);
    } catch (e) {
      if (mounted) showError(context, s, e);
    } finally {
      if (mounted) setState(() => _reading = false);
    }
  }

  Future<void> _save() async {
    setState(() => _saving = true);
    try {
      await s.staff.addReview(_id, _outcome, _note.text.trim());
      _note.clear();
      final reviews = await s.staff.reviews(_id);
      if (mounted) setState(() => _reviews = reviews);
    } catch (e) {
      if (mounted) showError(context, s, e);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  List<(String, String)> _facts() {
    final shop = _evidence?['business'] as Map<String, dynamic>?;
    final farm = _evidence?['farm'] as Map<String, dynamic>?;
    final second = _evidence?['second_opinion'] as Map<String, dynamic>?;
    final debt = _evidence?['debt'] as Map<String, dynamic>?;
    String cash(Object? v) => money(v as num? ?? 0, s.lang);
    String share(Object? v) => v == null ? '–' : '${num2(((v as num) * 100).round(), s.lang)}%';
    return [
      if (_evidence?['borrower_asked'] == true) ('ev_asked', s.t('yes')),
      if (debt != null) ...[('ev_debt', cash(debt['existing_monthly_bdt'])), ('ev_debt_share', share(debt['share']))],
      if (second != null)
        (
          'ev_second',
          s.t(
            second['clear_disagreement'] == true
                ? 'ev_disagrees'
                : second['agrees'] == true
                ? 'ev_agrees'
                : 'ev_differs',
          ),
        ),
      if (shop != null && (shop['khata_pages'] as num? ?? 0) > 0) ...[
        (
          'ev_pages',
          '${num2(shop['khata_pages'] as num, s.lang)} (${num2(shop['customers'] as num? ?? 0, s.lang)} ${s.t('ev_customers')})',
        ),
        ('ev_collections', cash(shop['monthly_collections_bdt'])),
        ('ev_owed', cash(shop['outstanding_bdt'])),
        ('ev_rate', share(shop['collection_rate'])),
        ('ev_debtor', share(shop['largest_debtor_share'])),
      ],
      if (shop != null && (shop['digital_sales_count'] as num? ?? 0) > 0)
        ('ev_digital', cash(shop['digital_sales_bdt'])),
      if (farm != null) ...[
        ('ev_farm', num2(farm['area_decimal'] as num, s.lang)),
        ('ev_farm_month', cash(farm['monthly_income_bdt'])),
        ('ev_harvest', readDate(farm['repay_after'], s.lang)),
      ],
    ];
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: s,
    builder: (context, _) {
      final facts = _facts();
      const muted = TextStyle(color: TColor.lightTextMuted);
      return Scaffold(
        appBar: AppBar(title: Text(s.t('case_title'))),
        body: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: TLayout.contentMaxWidth),
              child: ListView(
                padding: const EdgeInsets.all(TSpace.lg),
                children: [
                  Text(
                    money(widget.row['amount_bdt'] as num, s.lang),
                    style: const TextStyle(fontSize: TType.headline, fontWeight: TFont.semibold),
                  ),
                  Text(
                    [
                      if (widget.row['score'] != null)
                        '${s.t('score_word')} ${num2(widget.row['score'] as int, s.lang)}',
                      s.t('status_${widget.row['status']}'),
                      readDate(widget.row['created_at'], s.lang),
                    ].join(', '),
                    style: muted,
                  ),
                  if (facts.isNotEmpty) ...[
                    SectionHeader(s.t('evidence')),
                    Sheet(
                      children: [
                        for (final (label, value) in facts)
                          Padding(
                            padding: const EdgeInsets.symmetric(vertical: TSpace.md),
                            child: Row(
                              children: [
                                Expanded(child: Text(s.t(label), style: muted)),
                                const SizedBox(width: TSpace.md),
                                Text(value, style: const TextStyle(fontWeight: TFont.semibold)),
                              ],
                            ),
                          ),
                      ],
                    ),
                  ],
                  if (_evidence?['self_declared_income'] == true) Text(s.t('ev_self'), style: muted),
                  if (_canReview && s.aiAvailable && widget.row['score'] != null) ...[
                    const SizedBox(height: TSpace.lg),
                    OutlinedButton(
                      key: const Key('ai_brief'),
                      onPressed: _reading ? null : _readBrief,
                      child: Text(s.t(_reading ? 'ai_busy' : 'ai_brief')),
                    ),
                  ],
                  if (_brief != null) ...[
                    const SizedBox(height: TSpace.md),
                    Text('${_brief!['summary']}', key: const Key('ai_summary')),
                    for (final part in const ['strengths', 'concerns', 'questions'])
                      if ((_brief![part] as List? ?? []).isNotEmpty) ...[
                        const SizedBox(height: TSpace.md),
                        Text(s.t('ai_$part'), style: const TextStyle(fontWeight: TFont.semibold)),
                        for (final line in _brief![part] as List) Text('• $line'),
                      ],
                    const SizedBox(height: TSpace.sm),
                    Text(s.t('ai_note'), style: muted),
                  ],
                  if (_canReview) ...[
                    const SizedBox(height: TSpace.xl),
                    DropdownButtonFormField<String>(
                      isExpanded: true,
                      initialValue: _outcome,
                      decoration: InputDecoration(labelText: s.t('review_status')),
                      items: [
                        for (final value in const ['in_review', 'follow_up', 'closed'])
                          DropdownMenuItem(value: value, child: Text(s.t('rv_$value'))),
                      ],
                      onChanged: (value) => _outcome = value!,
                    ),
                    const SizedBox(height: TSpace.md),
                    TextField(
                      key: const Key('review_note'),
                      controller: _note,
                      maxLines: 3,
                      maxLength: 600,
                      decoration: InputDecoration(labelText: s.t('review_note')),
                      onChanged: (_) => setState(() {}),
                    ),
                    const SizedBox(height: TSpace.sm),
                    FilledButton(
                      key: const Key('save_review'),
                      onPressed: _saving || _note.text.trim().isEmpty ? null : _save,
                      child: Text(s.t('review_save')),
                    ),
                  ],
                  SectionHeader(s.t('review_history')),
                  if (_reviews?.isEmpty ?? false) Text(s.t('review_empty'), style: muted),
                  if (_reviews?.isNotEmpty ?? false)
                    Sheet(
                      children: [
                        for (final review in _reviews!)
                          ListTile(
                            title: Text('${(review['details'] as Map)['note']}'),
                            subtitle: Text(
                              '${s.t('rv_${(review['details'] as Map)['outcome']}')}, ${readDate(review['created_at'], s.lang)}',
                            ),
                          ),
                      ],
                    ),
                ],
              ),
            ),
          ),
        ),
      );
    },
  );
}
