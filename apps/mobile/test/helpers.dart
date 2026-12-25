import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:trustledger_app/api/api_client.dart';
import 'package:trustledger_app/api/trustledger_api.dart';
import 'package:trustledger_app/main.dart';
import 'package:trustledger_app/state/app_state.dart';
import 'package:trustledger_app/state/biometrics.dart';

/// A phone whose fingerprint reader says yes, or fails with [problem].
class FakeBiometrics implements Biometrics {
  String? problem;

  @override
  Future<Proof> sign({required String account, required String challenge, required String prompt}) async {
    if (problem != null) throw BiometricException(problem!);
    return (publicKey: 'key-$account', signature: 'signed-$challenge');
  }
}

/// A fake API backend recording every request.
class FakeBackend {
  FakeBackend({this.demoServer = true});

  /// false: a server with accounts, like the live site.
  final bool demoServer;

  /// An account made before email codes existed.
  bool olderAccount = false;
  final biometrics = FakeBiometrics();
  final reviews = <Map<String, dynamic>>[];
  final requests = <http.Request>[];
  final consents = <String>{};

  http.Response _json(Object body, [int status = 200]) =>
      http.Response.bytes(utf8.encode(jsonEncode(body)), status, headers: {'content-type': 'application/json'});

  Future<http.Response> handle(http.Request req) async {
    requests.add(req);
    final path = req.url.path;
    if (path == '/portal/config') {
      return _json({
        'demo_mode': demoServer,
        'demo_logins': !demoServer,
        'demo_staff': true,
        'bank_available': false,
        'till_available': false,
        'ai_available': true,
        'bhorsha_available': true,
        'ocr_available': true,
      });
    }
    if (path == '/portal/borrower/sign-in' && !req.body.contains('right-password')) return _json({'detail': 'no'}, 401);
    if (path == '/portal/borrower/sign-in' && olderAccount && !req.body.contains('@')) return _json({'step': 'email'});
    if (path == '/portal/borrower/sign-in' || path == '/portal/borrower/sign-up') {
      return _json({'step': 'code', 'ticket': 'ticket-1', 'email': 'm•••@example.com'});
    }
    if (path == '/portal/borrower/code/resend') return _json({'step': 'code'});
    if (path == '/portal/borrower/code') {
      if (!req.body.contains('123456')) return _json({'detail': 'wrong_code'}, 400);
      return _json({'step': 'biometric', 'challenge': 'challenge-1'});
    }
    if (path == '/portal/borrower/demo-login' || path == '/portal/borrower/biometric') {
      return _json({'token': 'tl1.u1.9999999999.sig', 'user_id': 'u1', 'expires_at': 1});
    }
    if (path == '/portal/borrower/profile') return _json({'gender': 'F', 'region': 'urban', 'division': 'Dhaka'});
    if (path == '/portal/borrower/applications') {
      if (req.method == 'POST') {
        return _json({'id': 'a2', 'amount_bdt': (jsonDecode(req.body) as Map)['amount_bdt']}, 201);
      }
      return _json([
        {'id': 'a2', 'amount_bdt': 9000, 'status': 'draft', 'created_at': '2026-12-20T10:00:00+00:00'},
        {
          'id': 'a1',
          'amount_bdt': 15000,
          'status': 'approved',
          'created_at': '2026-12-01T10:00:00+00:00',
          'decision_id': 'd1',
          'score': 691,
        },
      ]);
    }
    if (path == '/assistant/chat') return _json({'answer': 'Bills paid on time helped.', 'sources': <Object>[]});
    if (path == '/connect/open-bank/sample') {
      return _json({
        'transactions': [
          {'amount_bdt': 16500, 'type': 'income', 'direction': 'in', 'date': '2026-11-28', 'txn_id': 'b1'},
        ],
      });
    }
    if (path == '/portal/staff/demo-login') {
      return _json({
        'token': 'staff',
        'account': {
          'role': 'demo',
          'permissions': ['applications:read', 'applications:review'],
        },
      });
    }
    if (path == '/portal/staff/applications') {
      return _json([
        {
          'id': 'a9',
          'amount_bdt': 12000,
          'status': 'needs_review',
          'created_at': '2026-12-20T10:00:00+00:00',
          'score': 644,
        },
      ]);
    }
    if (path.endsWith('/evidence')) {
      return _json({
        'business': {'khata_pages': 1, 'customers': 4, 'monthly_collections_bdt': 17488, 'outstanding_bdt': 2000},
        'farm': null,
        'second_opinion': {'agrees': true},
        'self_declared_income': true,
      });
    }
    if (path.endsWith('/reviews')) {
      if (req.method == 'POST') reviews.add(jsonDecode(req.body) as Map<String, dynamic>);
      return _json([
        for (final r in reviews) {'details': r, 'created_at': '2026-12-20T10:00:00+00:00'},
      ]);
    }
    if (path.endsWith('/review-request')) return _json({'status': 'needs_review'});
    if (path == '/demo/personas') {
      return _json([
        {'key': 'moon', 'user_id': 'u1', 'group': 'F_urban', 'division': 'Dhaka', 'description': 'Moon'},
      ]);
    }
    if (path == '/auth/session') return _json({'token': 'tl1.u1.9999999999.sig', 'expires_at': 1, 'user_id': 'u1'});
    if (path == '/me' && req.method == 'GET') {
      return _json({'user_id': 'u1', 'group': 'F_urban', 'division': 'Dhaka', 'consents': consents.toList()});
    }
    if (path == '/consent' && req.method == 'POST') {
      consents.add((jsonDecode(req.body) as Map)['source'] as String);
      return _json({'status': 'granted'}, 201);
    }
    if (path.startsWith('/consent/') && req.method == 'DELETE') {
      consents.remove(path.split('/').last);
      return _json({'status': 'revoked'});
    }
    if (path.startsWith('/bhorsha/start') || path == '/bhorsha/start') {
      return _json({
        'session_id': 'b1',
        'turn': 1,
        'total_turns': 12,
        'dimension': 'savings',
        'question_text': 'আপনার জরুরি প্রয়োজনের জন্য প্রতি মাসে কিছু টাকা আলাদা করে সরিয়ে রাখার অভ্যাস আছে কি?',
        'english_translation': 'Do you have a regular habit of setting aside money each month for emergencies?',
      });
    }
    if (path == '/farm/assess') {
      return _json({
        'seasons': [
          {'crop': 'aman', 'season_year': 2025, 'status': 'seen', 'yield_index': 1.0},
        ],
        'months': [
          {'month': '2027-07', 'income_bdt': 0, 'cost_bdt': 40300},
          {'month': '2027-12', 'income_bdt': 163084, 'cost_bdt': 0},
        ],
        'repay_after': '2027-12',
      });
    }
    if (path == '/me' && req.method == 'DELETE') return _json({'status': 'deleted'});
    return _json({'detail': 'not found'}, 404);
  }

  AppState state() => AppState(
    biometrics: biometrics,
    api: TrustLedgerApi(ApiClient(baseUrl: 'http://test', client: MockClient(handle), baseDelay: Duration.zero)),
  );
}

Map<String, dynamic> moonResult() => {
  'trace_id': 't1',
  'status': 'approved',
  'summary_bn': 'আপনার ট্রাস্টলেজার স্কোর ৬৯১।',
  'grounded_tips': [
    {
      'feature': 'savings_ratio',
      'text': 'প্রতি মাসে আয়ের অন্তত ৫% সঞ্চয় করুন।',
      'source': {'title': 'ট্রাস্টলেজার স্কোর নির্দেশিকা', 'url': 'x', 'excerpt': 'y'},
    },
  ],
  'trace': [],
  'decision': {
    'decision_id': 'd1',
    'application_id': 'a1',
    'score': 691,
    'band': 'Good',
    'p_repay': 0.934,
    'approved': true,
    'reasons': [
      {
        'feature': 'bills_on_time',
        'label': 'Bills paid on time',
        'text': 'বিল সময়মতো পরিশোধ',
        'impact': 0.9,
        'kind': 'good',
      },
      {'feature': 'savings_ratio', 'label': 'Savings ratio', 'text': 'সঞ্চয় কম', 'impact': -0.1, 'kind': 'bad'},
    ],
  },
};

/// A signed-in Moon state backed by [FakeBackend], optionally with her decision loaded.
Future<AppState> signedIn(FakeBackend backend, {bool withResult = false}) async {
  final state = backend.state();
  await state.selectPersona({'user_id': 'u1', 'key': 'moon', 'group': 'F_urban'});
  if (withResult) state.result = moonResult();
  return state;
}

/// Pump the real app (router, theme, responsive frame) at [location].
Future<void> pumpApp(WidgetTester tester, AppState state, String location, {Size size = const Size(390, 844)}) async {
  tester.view.physicalSize = size * 3;
  tester.view.devicePixelRatio = 3;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(TrustLedgerApp(state: state, initialLocation: location));
  await tester.pumpAndSettle();
}
