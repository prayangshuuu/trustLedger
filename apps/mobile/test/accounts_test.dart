import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustledger_app/state/app_state.dart';

import 'helpers.dart';

Future<(FakeBackend, AppState)> _live() async {
  final backend = FakeBackend(demoServer: false);
  final state = backend.state();
  await state.loadConfig();
  state.toggleLanguage();
  return (backend, state);
}

Future<void> _tap(WidgetTester tester, String key) async {
  await tester.ensureVisible(find.byKey(Key(key)));
  await tester.pumpAndSettle();
  await tester.tap(find.byKey(Key(key)));
  await tester.pumpAndSettle();
}

const _tall = Size(390, 2400);

void main() {
  testWidgets('sign in, wrong password first, then the dashboard', (tester) async {
    final (_, state) = await _live();
    await pumpApp(tester, state, '/', size: _tall);
    await _tap(tester, 'try_demo_switch');
    await tester.enterText(find.byKey(const Key('username')), 'moon1');
    await tester.enterText(find.byKey(const Key('password')), 'wrong');
    await tester.pump();
    await _tap(tester, 'account_submit');
    expect(find.text('The username or password is incorrect.'), findsOneWidget);
    await tester.enterText(find.byKey(const Key('password')), 'right-password');
    await tester.pump();
    await _tap(tester, 'account_submit');
    expect(find.text('Latest score'), findsOneWidget);
    expect(find.text('691'), findsOneWidget);
    expect(state.isSampleBorrower, isFalse);
    expect(find.textContaining('Meets model criteria'), findsOneWidget); // a real borrower is not told "Approved"
  });

  testWidgets('sample borrower: new application, bank records, chat', (tester) async {
    final (backend, state) = await _live();
    await pumpApp(tester, state, '/login', size: _tall);
    await _tap(tester, 'sample_borrower');
    await tester.enterText(find.byKey(const Key('new_amount')), '7000');
    await tester.pump();
    await _tap(tester, 'new_application');
    expect((state.draftId, state.amount), ('a2', 7000));
    await _tap(tester, 'consent_bank');
    await _tap(tester, 'consent_continue');
    expect(backend.consents, contains('bank'));
    await _tap(tester, 'bank_sample');
    expect(find.text('1 bank transactions added'), findsOneWidget);
    await _tap(tester, 'get_score');
    expect(find.text('+ ৳ 16,500'), findsOneWidget);

    await tester.pumpWidget(const SizedBox()); // a fresh router
    await pumpApp(tester, state, '/assistant', size: _tall);
    await tester.tap(find.byKey(const Key('assistant_q1')).last);
    await tester.pumpAndSettle();
    expect(find.text('Bills paid on time helped.'), findsOneWidget);
  });

  testWidgets('loan officer opens a case and records a review', (tester) async {
    final (backend, state) = await _live();
    await pumpApp(tester, state, '/login', size: _tall);
    await _tap(tester, 'sample_officer');
    await _tap(tester, 'case_a9');
    expect(find.text('1 (4 customers)'), findsOneWidget);
    await tester.enterText(find.byKey(const Key('review_note')), 'Asked for the khata');
    await tester.pump();
    await _tap(tester, 'save_review');
    expect(backend.reviews.single, {'outcome': 'in_review', 'note': 'Asked for the khata'});
    expect(find.text('Asked for the khata'), findsOneWidget);
  });

  test('writes are never sent twice, and an expired session signs out', () async {
    final (backend, state) = await _live();
    await state.enterSample('moon');
    expect(backend.requests.where((r) => r.url.path.endsWith('demo-login')).length, 1);
    state.api.client.onExpired!();
    expect(state.hasSession, isFalse);
  });

  test('one sale seen by SMS and in the till counts once', () async {
    final (_, state) = await _live();
    state.setTransactions(Source.sms, [
      {'txn_id': 'A', 'amount_bdt': 1},
    ]);
    state.setTransactions(Source.till, [
      {'txn_id': 'A', 'amount_bdt': 1},
      {'txn_id': 'B', 'amount_bdt': 2},
    ]);
    expect(state.extractedTransactions.map((t) => t['txn_id']), ['A', 'B']);
    const row = {'txn_id': 'A', 'raw_hash': 'h', 'amount_bdt': 1};
    state.addStatement([row]);
    state.addStatement([
      row,
      {'txn_id': 'C', 'raw_hash': 'i', 'amount_bdt': 3},
    ]);
    expect(state.extractedTransactions.map((t) => t['txn_id']), ['A', 'C', 'B']);
  });
}
