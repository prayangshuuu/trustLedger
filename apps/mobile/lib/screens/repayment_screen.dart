import 'package:flutter/material.dart';

import '../design/theme.dart';
import '../l10n.dart';
import '../state/app_state.dart';
import '../widgets/common.dart';
import 'scaffold.dart';

class RepaymentScreen extends StatefulWidget {
  const RepaymentScreen({super.key, required this.state});

  final AppState state;

  @override
  State<RepaymentScreen> createState() => _RepaymentScreenState();
}

class _RepaymentScreenState extends State<RepaymentScreen> {
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    if (widget.state.loan == null) widget.state.refreshLoan();
  }

  Future<void> _do(Future<void> Function() action) async {
    setState(() => _busy = true);
    try {
      await action();
      await widget.state.refreshLoan();
    } catch (e) {
      if (mounted) showError(context, widget.state, e);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.state;
    return ListenableBuilder(
      listenable: s,
      builder: (context, _) {
        final loan = s.loan ?? {};
        final onTime = (loan['on_time_repayments'] as int?) ?? 0;
        final limit = (loan['credit_limit_bdt'] as num?)?.toDouble() ?? s.amount;
        final schedule = (loan['schedule'] as List?) ?? [];
        final upgraded = limit > s.amount + 1;
        final ladder = [s.amount, s.amount * 1.2, s.amount * 1.44];

        final limitCard = Card(
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: TSpace.sm),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(s.t('current_limit'), style: const TextStyle(color: TColor.lightTextMuted)),
                Text(
                  money(limit, s.lang),
                  key: const Key('current_limit'),
                  style: const TextStyle(
                    fontSize: TType.display,
                    height: 1.25,
                    fontWeight: TFont.semibold,
                    color: TColor.ink,
                  ),
                ),
                const SizedBox(height: TSpace.md),
                Row(
                  children: [
                    for (var i = 0; i < 3; i++)
                      Expanded(
                        child: Container(
                          height: 6,
                          margin: EdgeInsets.only(right: i < 2 ? 5 : 0),
                          color: i < onTime ? TColor.good : TColor.lightTrack,
                        ),
                      ),
                  ],
                ),
                const SizedBox(height: TSpace.sm),
                Text('${num2(onTime, s.lang)}/${num2(3, s.lang)} ${s.t('paid_on_time')}', key: const Key('paid_count')),
                if (onTime < schedule.length)
                  Text(
                    '${s.t('next_due')} ${shortDate(schedule[onTime]['due_date'] as String, s.lang)}',
                    key: const Key('next_due'),
                  ),
                if (loan['after_harvest'] == true) Text(s.t('after_harvest')),
              ],
            ),
          ),
        );

        final ladderList = [
          SectionHeader(s.t('limit_ladder')),
          Text(s.t('ladder_hint')),
          Sheet(
            children: [
              for (final step in ladder)
                ListTile(
                  leading: Icon(
                    limit >= step - 1 ? Icons.check_circle : Icons.lock_outline,
                    color: limit >= step - 1 ? TColor.good : TColor.lightTextMuted,
                  ),
                  title: Text(money(step, s.lang)),
                ),
            ],
          ),
        ];

        final actionBtn = onTime >= 3 && !upgraded
            ? FilledButton(
                key: const Key('unlock_limit'),
                style: FilledButton.styleFrom(backgroundColor: TColor.good),
                onPressed: _busy ? null : () => _do(() => s.api.upgradeLimit(s.applicationId!)),
                child: Text(s.t('unlock_limit')),
              )
            : null;

        final payBtn = onTime < 3
            ? FilledButton(
                key: const Key('pay_installment'),
                onPressed: _busy
                    ? null
                    : () => _do(() => s.api.repay(s.applicationId!, s.amount / 3, 'app-${onTime + 1}')),
                child: Text(s.t('pay_installment')),
              )
            : null;

        return TLScaffold(
          state: s,
          title: s.t('repay_title'),
          body: ListView(padding: const EdgeInsets.all(TSpace.lg), children: [limitCard, ...ladderList]),
          bottom: s.isSampleBorrower ? payBtn ?? actionBtn : null,
        );
      },
    );
  }
}
