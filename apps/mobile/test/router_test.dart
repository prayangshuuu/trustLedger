import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustledger_app/router.dart';
import 'package:trustledger_app/design/theme.dart';

import 'helpers.dart';

void main() {
  test('protected routes redirect without a session or decision', () async {
    final anon = FakeBackend().state();
    for (final r in [Routes.consent, Routes.score, Routes.repay, Routes.settings]) {
      expect(redirectFor(anon, r), Routes.home);
    }
    expect(redirectFor(anon, Routes.home), isNull);

    final signed = await signedIn(FakeBackend());
    expect(redirectFor(signed, Routes.consent), isNull);
    expect(redirectFor(signed, Routes.score), Routes.connect);
    expect(redirectFor(signed, Routes.repay), Routes.connect);
    signed.result = moonResult();
    expect(redirectFor(signed, Routes.score), isNull);
    expect(redirectFor(signed, Routes.repay), isNull);
  });

  testWidgets('deep link without a session lands on welcome', (tester) async {
    await pumpApp(tester, FakeBackend().state(), '/reasons');
    expect(find.byKey(const Key('use_own_data')), findsOneWidget);
  });

  testWidgets('wide screens keep the page at a readable width under a full-width header', (tester) async {
    final state = await signedIn(FakeBackend(), withResult: true);
    await pumpApp(tester, state, '/score', size: const Size(1280, 800));
    expect(tester.getSize(find.byType(AppBar).last).width, 1280);
    expect(tester.getSize(find.byKey(const Key('band_chip'))).width, lessThanOrEqualTo(TLayout.contentMaxWidth));
  });

  testWidgets('sample accounts open in a sheet, not on the welcome page', (tester) async {
    final state = FakeBackend().state();
    await state.loadConfig();
    await pumpApp(tester, state, '/');
    expect(find.byKey(const Key('persona_moon')), findsNothing);
    await tester.tap(find.byKey(const Key('try_demo_switch')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('persona_moon')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('consent_continue')), findsOneWidget);
  });
}
