import 'package:flutter/material.dart';

import '../design/theme.dart';
import '../state/app_state.dart';

/// Lets the borrower compare every khata line with the paper. An unchecked page never counts.
class KhataSheet extends StatefulWidget {
  const KhataSheet({super.key, required this.state, required this.page, required this.onSaved});

  final AppState state;
  final Map<String, dynamic> page;
  final VoidCallback onSaved;

  @override
  State<KhataSheet> createState() => _KhataSheetState();
}

class _Row {
  _Row(Map<String, dynamic> e)
    : name = TextEditingController(text: '${e['customer_name'] ?? ''}'),
      amount = TextEditingController(text: _plain(e['amount_bdt'])),
      direction = e['direction'] == 'out' ? 'out' : 'in',
      date = e['date'] as String?,
      unsure = ((e['sure'] as num?) ?? 1) < 0.97;

  static String _plain(Object? v) => v is num ? (v % 1 == 0 ? '${v.toInt()}' : '$v') : '';

  final TextEditingController name;
  final TextEditingController amount;
  String direction;
  String? date;
  bool unsure;

  double get value => double.tryParse(amount.text.trim()) ?? 0;

  void dispose() {
    name.dispose();
    amount.dispose();
  }
}

class _KhataSheetState extends State<KhataSheet> {
  late final List<_Row> _rows = [
    for (final e in (widget.page['entries'] as List?) ?? []) _Row((e as Map).cast<String, dynamic>()),
  ];

  AppState get s => widget.state;

  @override
  void dispose() {
    for (final r in _rows) {
      r.dispose();
    }
    super.dispose();
  }

  Future<void> _pickDate(_Row r) async {
    final now = DateTime.now();
    final d = await showDatePicker(
      context: context,
      initialDate: DateTime.tryParse(r.date ?? '') ?? now,
      firstDate: DateTime(now.year - 3),
      lastDate: now,
    );
    if (d != null) setState(() => r.date = d.toIso8601String().substring(0, 10));
  }

  void _save() {
    widget.page['entries'] = [
      for (final r in _rows)
        {
          'customer_name': r.name.text.trim(),
          'amount_bdt': r.value,
          'direction': r.direction,
          'date': r.date,
        },
    ];
    widget.page['confidence'] = 1.0;
    widget.onSaved();
    Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) {
    final valid = _rows.isNotEmpty && _rows.every((r) => r.value > 0);
    return SafeArea(
      child: Padding(
        padding: EdgeInsets.fromLTRB(
          TSpace.lg,
          TSpace.lg,
          TSpace.lg,
          MediaQuery.of(context).viewInsets.bottom + TSpace.lg,
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              s.t('khata'),
              style: const TextStyle(fontSize: TType.headline, fontWeight: TFont.bold),
            ),
            Text(s.t('khata_check')),
            Flexible(
              child: ListView(
                shrinkWrap: true,
                children: [
                  for (final (i, r) in _rows.indexed)
                    Padding(
                      padding: const EdgeInsets.only(top: TSpace.md),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Row(
                            children: [
                              Expanded(
                                child: TextField(
                                  controller: r.name,
                                  decoration: InputDecoration(labelText: s.t('khata_customer')),
                                ),
                              ),
                              const SizedBox(width: TSpace.sm),
                              Expanded(
                                child: TextField(
                                  key: Key('khata_amount_$i'),
                                  controller: r.amount,
                                  keyboardType: const TextInputType.numberWithOptions(decimal: true),
                                  decoration: InputDecoration(
                                    labelText: s.t('amount'),
                                    helperText: r.unsure ? s.t('khata_unsure') : null,
                                    helperStyle: const TextStyle(color: TColor.warn),
                                  ),
                                  onChanged: (_) => setState(() => r.unsure = false),
                                ),
                              ),
                            ],
                          ),
                          Row(
                            children: [
                              Expanded(
                                child: DropdownButton<String>(
                                  isExpanded: true,
                                  value: r.direction,
                                  items: [
                                    DropdownMenuItem(value: 'in', child: Text(s.t('khata_in'))),
                                    DropdownMenuItem(value: 'out', child: Text(s.t('khata_out'))),
                                  ],
                                  onChanged: (v) => setState(() => r.direction = v!),
                                ),
                              ),
                              TextButton(onPressed: () => _pickDate(r), child: Text(r.date ?? s.t('date'))),
                              IconButton(
                                tooltip: s.t('delete'),
                                icon: const Icon(Icons.delete_outline, color: TColor.bad),
                                onPressed: () => setState(() => _rows.removeAt(i).dispose()),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                ],
              ),
            ),
            TextButton.icon(
              key: const Key('add_khata_row'),
              onPressed: () => setState(() => _rows.add(_Row({'direction': 'in'}))),
              icon: const Icon(Icons.add),
              label: Text(s.t('khata_add')),
            ),
            FilledButton(
              key: const Key('save_khata'),
              onPressed: valid ? _save : null,
              child: Text(s.t('save')),
            ),
          ],
        ),
      ),
    );
  }
}
