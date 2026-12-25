import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../design/theme.dart';
import '../l10n.dart';
import '../router.dart';
import '../state/app_state.dart';
import '../widgets/common.dart';
import 'scaffold.dart';

class LoanOfferScreen extends StatefulWidget {
  const LoanOfferScreen({super.key, required this.state});

  final AppState state;

  @override
  State<LoanOfferScreen> createState() => _LoanOfferScreenState();
}

class _LoanOfferScreenState extends State<LoanOfferScreen> {
  bool _busy = false;
  bool _agreed = false;

  @override
  void initState() {
    super.initState();
    final s = widget.state;
    // The payment dates; the page still works without them
    if (s.loan == null && s.applicationId != null) s.refreshLoan().catchError((_) {});
  }

  Future<void> _accept() async {
    final s = widget.state;
    setState(() => _busy = true);
    try {
      await s.api.disburse(s.applicationId!);
      await s.refreshLoan();
      if (!mounted) return;
      context.pushReplacement(Routes.repay);
    } catch (e) {
      if (mounted) showError(context, s, e, onRetry: _accept);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  List<Widget> _terms(AppState s) {
    final terms = s.loan?['terms'] as Map<String, dynamic>?;
    return [
      SectionHeader(s.t('terms_title')),
      for (final (label, value) in [
        ('terms_rate', '${num2(terms?['annual_rate_pct'] as num? ?? 0, s.lang)}%'),
        ('terms_fees', money(terms?['fees_bdt'] as num? ?? 0, s.lang)),
        ('terms_total', money(terms?['total_bdt'] as num? ?? s.amount, s.lang)),
      ])
        Padding(
          padding: const EdgeInsets.symmetric(vertical: TSpace.sm),
          child: Row(
            children: [
              Expanded(child: Text(s.t(label))),
              Text(value, style: const TextStyle(fontWeight: TFont.semibold)),
            ],
          ),
        ),
      Text(s.t('terms_sample'), style: const TextStyle(color: TColor.lightTextMuted)),
      CheckboxListTile(
        key: const Key('agree_terms'),
        contentPadding: EdgeInsets.zero,
        controlAffinity: ListTileControlAffinity.leading,
        title: Text(s.t('terms_agree')),
        value: _agreed,
        onChanged: (on) => setState(() => _agreed = on ?? false),
      ),
    ];
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.state;
    return ListenableBuilder(
      listenable: s,
      builder: (context, _) => TLScaffold(
        state: s,
        title: s.t(s.isSampleBorrower ? 'offer_title' : 'assessment_title'),
        body: ListView(
          padding: const EdgeInsets.all(TSpace.lg),
          children: [
            if (!s.isSampleBorrower) Text(s.t('lender_only'), style: const TextStyle(color: TColor.lightTextMuted)),
            Card(
              child: Padding(
                padding: const EdgeInsets.symmetric(vertical: TSpace.sm),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      s.t(s.isSampleBorrower ? 'offer_amount' : 'requested_amount'),
                      style: const TextStyle(color: TColor.lightTextMuted),
                    ),
                    FittedBox(
                      fit: BoxFit.scaleDown,
                      alignment: Alignment.centerLeft,
                      child: Text(
                        money(s.amount, s.lang),
                        key: const Key('offer_amount'),
                        style: const TextStyle(fontSize: 52, fontWeight: TFont.semibold, height: 1.25),
                      ),
                    ),
                    const SizedBox(height: TSpace.lg),
                    const Divider(),
                    Padding(
                      padding: const EdgeInsets.symmetric(vertical: TSpace.lg),
                      child: Row(
                        children: [
                          Expanded(child: Text(s.t('installments'))),
                          Text(money(s.amount / 3, s.lang), style: const TextStyle(fontWeight: TFont.semibold)),
                        ],
                      ),
                    ),
                    for (final due in (s.loan?['schedule'] as List? ?? []).cast<Map<String, dynamic>>()) ...[
                      const Divider(),
                      Padding(
                        padding: const EdgeInsets.symmetric(vertical: TSpace.md),
                        child: Row(
                          children: [
                            Expanded(child: Text(shortDate(due['due_date'] as String, s.lang))),
                            Text(money(due['amount_bdt'] as num? ?? s.amount / 3, s.lang)),
                          ],
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ),
            if (s.isSampleBorrower) ..._terms(s),
          ],
        ),
        bottom: !s.isSampleBorrower
            ? null
            : FilledButton(
                key: const Key('accept_offer'),
                onPressed: _busy || !_agreed ? null : _accept,
                child: _busy ? const CircularProgressIndicator(color: TColor.lightOnBrand) : Text(s.t('accept')),
              ),
      ),
    );
  }
}
