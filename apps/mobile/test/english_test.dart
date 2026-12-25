import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustledger_app/l10n.dart';
import 'package:trustledger_app/router.dart';

import 'helpers.dart';

final _bangla = RegExp('[\u0980-\u09E5\u09E6-\u09EF]');

void _expectOnlyEnglish(String where) {
  final texts = find
      .byType(RichText, skipOffstage: false)
      .evaluate()
      .map((e) => (e.widget as RichText).text.toPlainText())
      .where((t) => _bangla.hasMatch(t) && t != 'বাংলা'); // the language switch itself
  expect(texts, isEmpty, reason: where);
}

void main() {
  setUpAll(() async {
    final font = FontLoader('AnekBangla');
    for (final weight in ['Regular', 'Medium', 'SemiBold', 'Bold']) {
      font.addFont(rootBundle.load('assets/fonts/AnekBangla-$weight.ttf'));
    }
    await font.load();
  });

  for (final route in [
    Routes.home,
    Routes.consent,
    Routes.connect,
    Routes.review,
    Routes.bhorsha,
    Routes.score,
    Routes.reasons,
    Routes.loan,
    Routes.repay,
    Routes.settings,
    Routes.login,
    Routes.register,
    Routes.dashboard,
    Routes.assistant,
    Routes.officer,
  ]) {
    testWidgets('English mode has no Bangla text on $route', (tester) async {
      final state = await signedIn(FakeBackend(), withResult: true);
      state.toggleLanguage();
      expect(state.lang, 'en');
      await state.loadConfig();
      state.sampleSession = true;
      state.demoLogins = true;
      state.consents = {'bank', 'sms', 'bills', 'recharge', 'ocr', 'farm', 'bhorsha'};
      state.extractedTransactions = [
        {'amount_bdt': 150000, 'type': 'remittance', 'direction': 'out', 'date': '2027-05-01', 'counterparty': 'Ma'},
      ];
      state.extractedBills = [
        {'provider': 'DESCO', 'amount_bdt': 1240, 'due_date': '2027-05-09'},
      ];
      ((state.result!['grounded_tips'] as List).first as Map)['source'] = {
        'title': 'পারিবারিক বাজেট ও সঞ্চয় নির্দেশিকা (Bangla Financial Literacy)',
      };
      state.loan = {'on_time_repayments': 0, 'credit_limit_bdt': 15000, 'schedule': <dynamic>[]};
      state.result!['data_quality'] = {
        'confidence': 0.8,
        'months_covered': 6,
        'notes_bn': ['বিল ১টি মেলেনি', 'বিল ১টি মেলেনি'],
        'notes_en': ['One bill did not match', 'One bill did not match'],
      };
      await pumpApp(tester, state, route, size: const Size(390, 2400));
      _expectOnlyEnglish(route);
      if (route == Routes.reasons) {
        expect(find.textContaining('Your TrustLedger score is 691.'), findsOneWidget);
        expect(find.text('Save at least 5% of your income every month.'), findsOneWidget);
        expect(find.text('One bill did not match'), findsOneWidget);
      }
      if (route == Routes.review) {
        expect(find.text('− ৳ 1,50,000'), findsOneWidget);
        expect(find.textContaining('1 May 2027'), findsOneWidget);
        await tester.tap(find.byTooltip('Edit').last); // "remittance" used to crash the editor
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);
        expect(find.text('Save'), findsOneWidget);
        _expectOnlyEnglish('edit sheet');
      }
    });
  }

  test('money and dates', () {
    expect(money(999, 'en'), '৳ 999');
    expect(money(1234567, 'en'), '৳ 12,34,567');
    expect(money(15000, 'bn'), '৳ ১৫,০০০');
    expect(readDate('2027-05', 'en'), 'May 2027');
    expect(readDate('2027-05-01T10:00:00', 'en'), '1 May 2027');
    expect(readDate('soon', 'en'), 'soon');
    expect(readDate(null, 'en'), '');
  });
}
