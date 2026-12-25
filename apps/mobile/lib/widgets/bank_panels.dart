import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../api/api_client.dart';
import '../design/theme.dart';
import '../l10n.dart';
import '../platform/web_bridge.dart';
import '../state/app_state.dart';
import 'common.dart';

/// Loading, messages and the "added" line shared by the bank and the till.
abstract class _ImportState<T extends StatefulWidget> extends State<T> {
  bool busy = false;
  String? problem;

  AppState get s;
  Source get source;

  /// Prefix of the messages: bank_refused, till_down, ...
  String get prefix;

  Future<void> run(Future<void> Function() work) async {
    setState(() {
      busy = true;
      problem = null;
    });
    try {
      await work();
    } catch (e) {
      final status = e is ApiException ? e.status : null;
      problem = switch (status) {
        423 => '${prefix}_locked',
        413 || 422 when source == Source.statement => '${prefix}_unreadable',
        403 || 422 => '${prefix}_refused',
        503 => '${prefix}_down',
        _ => e is ApiException ? e.l10nKey : 'err_generic',
      };
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  void add(List<Map<String, dynamic>> rows) {
    s.setTransactions(source, rows);
    if (rows.isEmpty) problem = '${prefix}_empty';
  }

  List<Widget> footer() => [
    if (busy)
      const Padding(
        padding: EdgeInsets.only(top: TSpace.md),
        child: LinearProgressIndicator(),
      ),
    if (!busy && problem != null)
      Padding(
        padding: const EdgeInsets.only(top: TSpace.sm),
        child: Text(s.t(problem!), style: const TextStyle(color: TColor.warn)),
      ),
    if (!busy && problem == null && s.importedCount(source) > 0)
      Padding(
        padding: const EdgeInsets.only(top: TSpace.sm),
        child: Text(
          '${num2(s.importedCount(source), s.lang)} ${s.t('${prefix}_done')}',
          key: Key('${prefix}_done'),
          style: const TextStyle(color: TColor.good, fontWeight: TFont.semibold),
        ),
      ),
  ];

  Widget sampleButton(Future<List<Map<String, dynamic>>> Function() load) => Align(
    alignment: Alignment.centerLeft,
    child: OutlinedButton(
      key: Key('${prefix}_sample'),
      onPressed: busy ? null : () => run(() async => add(await load())),
      child: Text(s.t('${prefix}_sample')),
    ),
  );

  Widget secret(TextEditingController controller, String label) => TextField(
    key: Key(label),
    controller: controller,
    obscureText: true,
    autocorrect: false,
    enableSuggestions: false,
    decoration: InputDecoration(labelText: s.t(label)),
    onChanged: (_) => setState(() {}),
  );
}

/// Reads bank transactions with the borrower's own token, which lives in this form only.
class BankPanel extends StatefulWidget {
  const BankPanel({super.key, required this.state});

  final AppState state;

  @override
  State<BankPanel> createState() => _BankPanelState();
}

class _BankPanelState extends _ImportState<BankPanel> {
  final _token = TextEditingController();
  List<Map<String, dynamic>> _accounts = [];

  @override
  AppState get s => widget.state;
  @override
  Source get source => Source.bank;
  @override
  String get prefix => 'bank';

  @override
  void dispose() {
    _token.dispose();
    super.dispose();
  }

  Future<void> _use(Map<String, dynamic> account) => run(() async {
    add(await s.api.bankTransactions(s.userId!, _token.text.trim(), account));
    if (problem == null) {
      _token.clear();
      _accounts = [];
    }
  });

  @override
  Widget build(BuildContext context) => Column(
    key: const Key('bank_panel'),
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      SectionHeader(s.t('bank_title')),
      if (s.bankAvailable) ...[
        Text(s.t('bank_intro'), style: const TextStyle(color: TColor.lightTextMuted)),
        const SizedBox(height: TSpace.md),
        secret(_token, 'bank_token'),
        const SizedBox(height: TSpace.sm),
        OutlinedButton(
          key: const Key('bank_find'),
          onPressed: busy || _token.text.trim().isEmpty
              ? null
              : () => run(() async {
                  _accounts = await s.api.bankAccounts(s.userId!, _token.text.trim());
                  if (_accounts.isEmpty) problem = 'bank_none';
                }),
          child: Text(s.t('bank_find')),
        ),
        if (_accounts.isNotEmpty) ...[
          const SizedBox(height: TSpace.md),
          Text(s.t('bank_pick')),
          Sheet(
            children: [
              for (final account in _accounts)
                ListTile(
                  title: Text('${account['label']}'),
                  subtitle: Text('${account['bank_id']}'),
                  trailing: const Icon(Icons.arrow_forward, color: TColor.ink),
                  onTap: busy ? null : () => _use(account),
                ),
            ],
          ),
        ],
        const SizedBox(height: TSpace.sm),
      ],
      if (s.sampleSession) sampleButton(() => s.api.sampleBank(s.userId!)),
      ...footer(),
    ],
  );
}

/// Shopkeepers: customer payments to an M-Pesa till.
class TillPanel extends StatefulWidget {
  const TillPanel({super.key, required this.state});

  final AppState state;

  @override
  State<TillPanel> createState() => _TillPanelState();
}

class _TillPanelState extends _ImportState<TillPanel> {
  final _number = TextEditingController();
  final _token = TextEditingController();

  @override
  AppState get s => widget.state;
  @override
  Source get source => Source.till;
  @override
  String get prefix => 'till';

  @override
  void dispose() {
    _number.dispose();
    _token.dispose();
    super.dispose();
  }

  bool get _valid => RegExp(r'^\d{5,7}$').hasMatch(_number.text.trim()) && _token.text.trim().isNotEmpty;

  @override
  Widget build(BuildContext context) => Column(
    key: const Key('till_panel'),
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      SectionHeader(s.t('till_title')),
      if (s.tillAvailable) ...[
        Text(s.t('till_intro'), style: const TextStyle(color: TColor.lightTextMuted)),
        const SizedBox(height: TSpace.md),
        TextField(
          key: const Key('till_number'),
          controller: _number,
          keyboardType: TextInputType.number,
          decoration: InputDecoration(labelText: s.t('till_number')),
          onChanged: (_) => setState(() {}),
        ),
        const SizedBox(height: TSpace.md),
        secret(_token, 'till_token'),
        const SizedBox(height: TSpace.sm),
        OutlinedButton(
          key: const Key('till_find'),
          onPressed: busy || !_valid
              ? null
              : () => run(() async {
                  add(await s.api.tillPayments(s.userId!, _token.text.trim(), _number.text.trim()));
                  if (problem == null) _token.clear();
                }),
          child: Text(s.t('till_find')),
        ),
        const SizedBox(height: TSpace.sm),
      ],
      if (s.sampleSession) sampleButton(() => s.api.sampleTill(s.userId!)),
      ...footer(),
    ],
  );
}

/// The PDF statement from the bKash app. The file and its password are used once and not kept.
class StatementPanel extends StatefulWidget {
  const StatementPanel({super.key, required this.state});

  final AppState state;

  @override
  State<StatementPanel> createState() => _StatementPanelState();
}

class _StatementPanelState extends _ImportState<StatementPanel> {
  final _password = TextEditingController();

  @override
  AppState get s => widget.state;
  @override
  Source get source => Source.statement;
  @override
  String get prefix => 'statement';

  @override
  void dispose() {
    _password.dispose();
    super.dispose();
  }

  Future<void> _read(List<int> bytes, String name, String password) => run(() async {
    s.addStatement(await s.api.uploadStatement(s.userId!, bytes, name, password));
    _password.clear();
  });

  Future<void> _pick() async {
    final file = await pickFile(accept: pdfFile);
    if (file != null) await _read(file.bytes, file.name, _password.text.trim());
  }

  Future<void> _sample() async {
    final file = await rootBundle.load('assets/demo/bkash_statement.pdf');
    await _read(file.buffer.asUint8List(), 'bkash_statement.pdf', '01000000000');
  }

  @override
  Widget build(BuildContext context) => Column(
    key: const Key('statement_panel'),
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      SectionHeader(s.t('statement_title')),
      Text(s.t('statement_intro'), style: const TextStyle(color: TColor.lightTextMuted)),
      const SizedBox(height: TSpace.md),
      secret(_password, 'statement_password'),
      const SizedBox(height: TSpace.sm),
      OutlinedButton(
        key: const Key('statement_pick'),
        onPressed: busy ? null : _pick,
        child: Text(s.t('statement_pick')),
      ),
      if (s.isSampleBorrower) ...[
        const SizedBox(height: TSpace.sm),
        OutlinedButton(
          key: const Key('statement_sample'),
          onPressed: busy ? null : _sample,
          child: Text(s.t('statement_sample')),
        ),
      ],
      ...footer(),
    ],
  );
}
