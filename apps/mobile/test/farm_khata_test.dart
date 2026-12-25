import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'helpers.dart';

void main() {
  testWidgets('farm panel sends the field and shows the forecast', (tester) async {
    final backend = FakeBackend()..consents.add('farm');
    final state = await signedIn(backend);
    await pumpApp(tester, state, '/connect', size: const Size(390, 1600));

    final check = find.byKey(const Key('farm_check'));
    expect(tester.widget<OutlinedButton>(check).onPressed, isNull);
    await tester.enterText(find.byKey(const Key('farm_area')), '300');
    await tester.enterText(find.byKey(const Key('farm_lat')), '51.5'); // London
    await tester.enterText(find.byKey(const Key('farm_lon')), '89.371');
    await tester.pump();
    expect(tester.widget<OutlinedButton>(check).onPressed, isNull);
    await tester.enterText(find.byKey(const Key('farm_lat')), '24.851');
    await tester.pump();
    await tester.tap(check);
    await tester.pumpAndSettle();

    final sent = jsonDecode(backend.requests.last.body) as Map;
    expect(sent['crops'], ['aman']);
    expect(sent['area_decimal'], 300);
    expect(find.textContaining('১,৬৩,০৮৪'), findsOneWidget);
  });

  testWidgets('a khata page counts only after the borrower saves it', (tester) async {
    final state = await signedIn(FakeBackend());
    state.extractedBills = [
      {
        'document_type': 'khata_page',
        'confidence': 0.5,
        'entries': [
          {'customer_name': 'Rahim', 'amount_bdt': 850.0, 'direction': 'out', 'date': '2026-10-03', 'sure': 0.6},
        ],
      },
    ];
    await pumpApp(tester, state, '/review', size: const Size(390, 1200));
    expect(find.text('মিলিয়ে না নিলে গণনা হবে না'), findsOneWidget);

    await tester.tap(find.byKey(const Key('edit_bill_0')));
    await tester.pumpAndSettle();
    expect(find.text('এই সংখ্যাটি অস্পষ্ট'), findsOneWidget);
    await tester.tap(find.byKey(const Key('add_khata_row')));
    await tester.pumpAndSettle();
    final save = find.byKey(const Key('save_khata'));
    expect(tester.widget<FilledButton>(save).onPressed, isNull); // the new line has no amount yet
    await tester.enterText(find.byKey(const Key('khata_amount_1')), '500');
    await tester.pump();
    await tester.tap(save);
    await tester.pumpAndSettle();

    final page = state.extractedBills.single;
    expect(page['confidence'], 1.0);
    expect((page['entries'] as List).length, 2);
    expect(find.text('মিলিয়ে না নিলে গণনা হবে না'), findsNothing);
  });

  testWidgets('a khata page is not announced as a bill of zero taka', (tester) async {
    final state = await signedIn(FakeBackend()..consents.addAll({'ocr'}));
    state.lastDocument = {
      'document_type': 'khata_page',
      'extracted_fields': {
        'entries': [
          {'amount_bdt': 2400, 'direction': 'out'},
          {'amount_bdt': 1000, 'direction': 'out'},
        ],
      },
    };
    await pumpApp(tester, state, '/connect');
    expect(find.text('খাতার পাতা পড়া হয়েছে: ২ টি হিসাব'), findsOneWidget);
  });

  testWidgets('a declined borrower can ask a person to check', (tester) async {
    final backend = FakeBackend();
    final state = await signedIn(backend, withResult: true);
    state.lang = 'en';
    state.result!['status'] = 'rejected';
    await pumpApp(tester, state, '/reasons');
    await tester.scrollUntilVisible(find.byKey(const Key('ask_person')), 200);
    await tester.ensureVisible(find.byKey(const Key('ask_person')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('ask_person')));
    await tester.pumpAndSettle();
    expect(find.text('Your application has been sent to a loan officer.'), findsOneWidget);
    expect(backend.requests.last.url.path, '/portal/borrower/applications/a1/review-request');
  });

  testWidgets('terms must be agreed to before accepting a loan', (tester) async {
    final state = await signedIn(FakeBackend(), withResult: true);
    await pumpApp(tester, state, '/loan');
    FilledButton accept() => tester.widget(find.byKey(const Key('accept_offer')));
    expect(accept().onPressed, isNull);
    await tester.scrollUntilVisible(find.byKey(const Key('agree_terms')), 200);
    await tester.tap(find.byKey(const Key('agree_terms')));
    await tester.pumpAndSettle();
    expect(accept().onPressed, isNotNull);
  });

  testWidgets('the privacy notice names every place data goes', (tester) async {
    final state = FakeBackend().state();
    await pumpApp(tester, state, '/privacy');
    expect(find.textContaining('ডিপসিক'), findsNothing);
    state
      ..hostedAbroad = true
      ..externalAi = true
      ..toggleLanguage();
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(find.textContaining('server outside Bangladesh'), 100);
    expect(find.textContaining('server outside Bangladesh'), findsOneWidget);
    await tester.scrollUntilVisible(find.textContaining('DeepSeek'), 100);
    expect(find.textContaining('DeepSeek'), findsOneWidget);
  });
}
