import 'package:flutter/material.dart';

import '../design/theme.dart';
import '../l10n.dart';
import '../state/app_state.dart';

/// Lets the borrower correct what was read from a bill or receipt.
class BillSheet extends StatefulWidget {
  const BillSheet({super.key, required this.state, required this.bill, required this.onSaved});

  final AppState state;
  final Map<String, dynamic> bill;
  final VoidCallback onSaved;

  @override
  State<BillSheet> createState() => _BillSheetState();
}

class _BillSheetState extends State<BillSheet> {
  late final _nameKey = widget.bill['document_type'] == 'receipt' ? 'merchant_or_platform' : 'provider';
  late final _amount = TextEditingController(text: '${widget.bill['amount_bdt'] ?? ''}');
  late final _name = TextEditingController(text: '${widget.bill[_nameKey] ?? ''}');
  late DateTime? _due = DateTime.tryParse('${widget.bill['due_date'] ?? ''}');

  AppState get s => widget.state;

  @override
  void dispose() {
    _amount.dispose();
    _name.dispose();
    super.dispose();
  }

  Future<void> _pickDate() async {
    final now = DateTime.now();
    final picked = await showDatePicker(
      context: context,
      initialDate: _due ?? now,
      firstDate: DateTime(now.year - 3),
      lastDate: DateTime(now.year + 1, 12, 31),
    );
    if (picked != null) setState(() => _due = picked);
  }

  void _save() {
    widget.bill
      ..['amount_bdt'] = double.parse(_amount.text)
      ..[_nameKey] = _name.text.trim()
      ..['confidence'] = 1.0;
    if (_nameKey == 'provider') widget.bill['due_date'] = _due?.toIso8601String().substring(0, 10);
    widget.onSaved();
    Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) => SafeArea(
    child: SingleChildScrollView(
      padding: EdgeInsets.fromLTRB(
        TSpace.lg,
        TSpace.xl,
        TSpace.lg,
        MediaQuery.viewInsetsOf(context).bottom + TSpace.lg,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(s.t('edit'), style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: TSpace.lg),
          TextField(
            key: const Key('bill_amount'),
            controller: _amount,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: InputDecoration(labelText: s.t('amount')),
            onChanged: (_) => setState(() {}),
          ),
          const SizedBox(height: TSpace.md),
          TextField(
            controller: _name,
            decoration: InputDecoration(labelText: s.t('provider')),
          ),
          if (_nameKey == 'provider') ...[
            const SizedBox(height: TSpace.md),
            OutlinedButton(
              onPressed: _pickDate,
              child: Text(
                _due == null ? s.t('due_date') : '${s.t('due_date')}: ${readDate(_due!.toIso8601String(), s.lang)}',
              ),
            ),
          ],
          const SizedBox(height: TSpace.lg),
          FilledButton(
            key: const Key('save_bill'),
            onPressed: (double.tryParse(_amount.text) ?? 0) > 0 ? _save : null,
            child: Text(s.t('save')),
          ),
        ],
      ),
    ),
  );
}
