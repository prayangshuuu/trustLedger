// The live site's flow against a running API with accounts (DEMO_MODE=false, DEMO_LOGINS=true):
//   flutter test integration_test/accounts_test.dart -d <device> --dart-define=API_BASE_URL=http://127.0.0.1:8000
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:trustledger_app/main.dart';
import 'package:trustledger_app/state/app_state.dart';

Future<void> _wait(WidgetTester tester, Finder finder, {int seconds = 60}) async {
  for (var i = 0; i < seconds * 5; i++) {
    await tester.pump(const Duration(milliseconds: 200));
    if (finder.evaluate().isNotEmpty) return;
  }
  final shown = find.byType(Text).evaluate().map((e) => (e.widget as Text).data).whereType<String>().toList();
  fail('$finder did not appear. On screen: $shown');
}

Future<void> _tap(WidgetTester tester, String key) async {
  final target = find.byKey(Key(key));
  if (target.evaluate().isEmpty) {
    for (var i = 0; i < 10 && target.evaluate().isEmpty; i++) {
      await tester.pump(const Duration(milliseconds: 300));
      final list = find.byType(Scrollable).hitTestable();
      if (target.evaluate().isEmpty && list.evaluate().isNotEmpty) {
        await tester.drag(list.first, const Offset(0, -250), warnIfMissed: false);
      }
    }
  }
  await _wait(tester, target);
  await tester.ensureVisible(target.last);
  await tester.pump(const Duration(milliseconds: 500));
  await tester.tap(target.last, warnIfMissed: false);
  await tester.pump(const Duration(milliseconds: 700));
}

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  Future<AppState> newApplication(WidgetTester tester, List<String> sources) async {
    final state = AppState();
    await state.loadConfig();
    state.toggleLanguage();
    await tester.pumpWidget(TrustLedgerApp(state: state, initialLocation: '/login'));
    await _tap(tester, 'sample_borrower');
    await _tap(tester, 'new_application');
    for (final source in ['sms', 'bills', 'recharge', 'ocr', 'bank']) {
      await _wait(tester, find.byKey(Key('consent_$source')));
      final on = tester.widget<SwitchListTile>(find.byKey(Key('consent_$source'))).value;
      if (on != sources.contains(source)) await _tap(tester, 'consent_$source');
    }
    await _tap(tester, 'consent_continue');
    return state;
  }

  testWidgets('sample borrower: messages, score, reasons, whole loan', (tester) async {
    final state = await newApplication(tester, ['sms', 'bills', 'recharge']);
    await _tap(tester, 'import_sms');
    await _wait(tester, find.textContaining('SMS ready'));
    await _tap(tester, 'get_score');
    await _tap(tester, 'confirm_review');
    await _wait(tester, find.byKey(const Key('band_chip')), seconds: 90);
    expect(state.result!['status'], 'approved');
    expect(state.draftId, isNull);
    await _tap(tester, 'see_reasons');
    await _tap(tester, 'see_offer');
    await _tap(tester, 'agree_terms');
    await _tap(tester, 'accept_offer');
    for (var i = 1; i <= 3; i++) {
      await _tap(tester, 'pay_installment');
      await _wait(tester, find.textContaining('$i/3'));
    }
    await _tap(tester, 'unlock_limit');
    await _wait(tester, find.text('৳ 18,000'));
  });

  testWidgets('sample borrower: a bKash statement alone reaches a score', (tester) async {
    final state = await newApplication(tester, ['sms']);
    await _tap(tester, 'statement_sample');
    await _wait(tester, find.byKey(const Key('statement_done')));
    expect(state.extractedTransactions.length, 66);
    await _tap(tester, 'get_score');
    await _tap(tester, 'confirm_review');
    await _wait(tester, find.byKey(const Key('band_chip')), seconds: 90);
    expect(state.result!['status'], 'approved');
  });

  testWidgets('sample borrower: bank and till records reach a score', (tester) async {
    final state = await newApplication(tester, ['bank']);
    await _tap(tester, 'bank_sample');
    await _wait(tester, find.byKey(const Key('bank_done')));
    await _tap(tester, 'till_sample');
    await _wait(tester, find.byKey(const Key('till_done')));
    expect(state.extractedTransactions.length, 48);
    await _tap(tester, 'get_score');
    await _tap(tester, 'confirm_review');
    await _wait(tester, find.byKey(const Key('band_chip')), seconds: 90);
  });

  testWidgets('loan officer reviews a case', (tester) async {
    final state = AppState();
    await state.loadConfig();
    state.toggleLanguage();
    await tester.pumpWidget(TrustLedgerApp(state: state, initialLocation: '/login'));
    await _tap(tester, 'sample_officer');
    await _wait(tester, find.textContaining('Needs review'));
    await tester.tap(find.textContaining('Needs review').first);
    await _wait(tester, find.text('Evidence'));
    await tester.enterText(find.byKey(const Key('review_note')), 'Checked on a phone');
    await _tap(tester, 'save_review');
    await _wait(tester, find.text('Checked on a phone'));
  });
}
