import 'api_client.dart';

/// Typed wrappers around the TrustLedger REST API.
class TrustLedgerApi {
  TrustLedgerApi(this.client);

  final ApiClient client;

  Future<Map<String, dynamic>> config() async => await client.get('/portal/config') as Map<String, dynamic>;

  Future<String> _open(String path, Object body) async {
    final session = await client.post(path, body) as Map<String, dynamic>;
    client.token = session['token'] as String;
    return session['user_id'] as String;
  }

  /// The first of three steps. The reply says which comes next: email, code or biometric.
  Future<Map<String, dynamic>> startSignIn(Map<String, String> values, {required bool register}) async =>
      await client.post('/portal/borrower/${register ? 'sign-up' : 'sign-in'}', values) as Map<String, dynamic>;

  Future<Map<String, dynamic>> checkCode(String ticket, String code) async =>
      await client.post('/portal/borrower/code', {'ticket': ticket, 'code': code}) as Map<String, dynamic>;

  Future<void> resendCode(String ticket) => client.post('/portal/borrower/code/resend', {'ticket': ticket});

  Future<String> finishSignIn(String ticket, String publicKey, String signature) =>
      _open('/portal/borrower/biometric', {
        'ticket': ticket,
        'app': {'public_key': publicKey, 'signature': signature},
      });

  Future<String> demoLogin(String persona) => _open('/portal/borrower/demo-login', {'persona': persona});

  Future<Map<String, dynamic>> profile() async => await client.get('/portal/borrower/profile') as Map<String, dynamic>;

  Future<void> saveProfile(Map<String, String> profile) => client.put('/portal/borrower/profile', profile);

  Future<List<Map<String, dynamic>>> applications() async =>
      (await client.get('/portal/borrower/applications') as List).cast<Map<String, dynamic>>();

  Future<Map<String, dynamic>> createDraft(int amount, int existing) async =>
      await client.post('/portal/borrower/applications', {'amount_bdt': amount, 'existing_monthly_bdt': existing})
          as Map<String, dynamic>;

  Future<void> updateDraft(String id, int amount) =>
      client.put('/portal/borrower/applications/$id', {'amount_bdt': amount});

  Future<void> deleteDraft(String id) => client.delete('/portal/borrower/applications/$id');

  Future<Map<String, dynamic>> ask(String message, List<Map<String, String>> history, String lang) async =>
      await client.post('/assistant/chat', {
            'message': message,
            'history': history.length > 6 ? history.sublist(history.length - 6) : history,
            'lang': lang,
          })
          as Map<String, dynamic>;

  Future<List<Map<String, dynamic>>> _records(
    String path,
    Map<String, String> body, [
    String key = 'transactions',
  ]) async => ((await client.post(path, body) as Map<String, dynamic>)[key] as List).cast<Map<String, dynamic>>();

  Future<List<Map<String, dynamic>>> bankAccounts(String userId, String token) =>
      _records('/connect/open-bank/accounts', {'user_id': userId, 'access_token': token}, 'accounts');

  Future<List<Map<String, dynamic>>> bankTransactions(String userId, String token, Map<String, dynamic> account) =>
      _records('/connect/open-bank', {
        'user_id': userId,
        'access_token': token,
        'bank_id': account['bank_id'] as String,
        'account_id': account['account_id'] as String,
      });

  Future<List<Map<String, dynamic>>> tillPayments(String userId, String token, String shortCode) =>
      _records('/connect/mpesa-till', {'user_id': userId, 'access_token': token, 'short_code': shortCode});

  Future<List<Map<String, dynamic>>> sampleBank(String userId) =>
      _records('/connect/open-bank/sample', {'user_id': userId});

  Future<List<Map<String, dynamic>>> sampleTill(String userId) =>
      _records('/connect/mpesa-till/sample', {'user_id': userId});

  Future<List<dynamic>> personas() async => await client.get('/demo/personas') as List<dynamic>;

  Future<void> resetDemo() async => client.post('/demo/reset');

  Future<void> startSession(String userId) async {
    final resp = await client.post('/auth/session', {'user_id': userId}) as Map<String, dynamic>;
    client.token = resp['token'] as String;
  }

  Future<void> grantConsent(String userId, String source) =>
      client.post('/consent', {'user_id': userId, 'source': source});

  Future<void> revokeConsent(String source) => client.delete('/consent/$source');

  Future<Map<String, dynamic>> me() async => await client.get('/me') as Map<String, dynamic>;

  Future<Map<String, dynamic>> apply(String userId, double amount, {List<String>? sms, String? draft}) async =>
      await client.post('/apply', {'user_id': userId, 'amount_bdt': amount, 'sms': ?sms, 'application_id': ?draft})
          as Map<String, dynamic>;

  /// [documentType] null lets the server detect the type (bill, receipt or khata page).
  Future<Map<String, dynamic>> uploadDocument(
    String userId,
    List<int> bytes,
    String filename, {
    String? documentType = 'utility_bill',
  }) async =>
      await client.postFile('/documents', {'user_id': userId, 'document_type': ?documentType}, bytes, filename)
          as Map<String, dynamic>;

  Future<Map<String, dynamic>> assessFarm(
    String userId,
    double latitude,
    double longitude,
    double areaDecimal,
    List<String> crops,
  ) async =>
      await client.post('/farm/assess', {
            'user_id': userId,
            'latitude': latitude,
            'longitude': longitude,
            'area_decimal': areaDecimal,
            'crops': crops,
          })
          as Map<String, dynamic>;

  Future<Map<String, dynamic>> bhorshaStart(String userId) async =>
      await client.post('/bhorsha/start', {'user_id': userId}) as Map<String, dynamic>;

  Future<Map<String, dynamic>> bhorshaAnswer(String sessionId, String answer, double elapsed, String lang) async =>
      await client.post('/bhorsha/$sessionId/answer', {'answer': answer, 'elapsed_seconds': elapsed, 'lang': lang})
          as Map<String, dynamic>;

  Future<Map<String, dynamic>> bhorshaResult(String sessionId) async =>
      await client.get('/bhorsha/$sessionId/result') as Map<String, dynamic>;

  Future<Map<String, dynamic>> explain(String decisionId) async =>
      await client.get('/explain/$decisionId') as Map<String, dynamic>;

  Future<Map<String, dynamic>> loan(String applicationId) async =>
      await client.get('/loans/$applicationId') as Map<String, dynamic>;

  Future<Map<String, dynamic>> disburse(String applicationId) async =>
      await client.post('/loans/$applicationId/disburse', {'accepted_terms': true}) as Map<String, dynamic>;

  Future<Map<String, dynamic>> repay(String applicationId, double amount, String key) async =>
      await client.post('/loans/$applicationId/repayments', {
            'amount_bdt': amount,
            'on_time': true,
            'idempotency_key': key,
          })
          as Map<String, dynamic>;

  Future<Map<String, dynamic>> upgradeLimit(String applicationId) async =>
      await client.post('/loans/$applicationId/limit-upgrade') as Map<String, dynamic>;

  Future<Map<String, dynamic>> registerUser({
    String? phone,
    String gender = 'F',
    String region = 'urban',
    String division = 'Dhaka',
  }) async {
    final resp =
        await client.post('/auth/register', {'phone': ?phone, 'gender': gender, 'region': region, 'division': division})
            as Map<String, dynamic>;
    client.token = resp['token'] as String;
    return resp;
  }

  Future<Map<String, dynamic>> uploadSms(String userId, {List<int>? bytes, String? filename, String? rawText}) async {
    if (bytes != null && filename != null) {
      return await client.postFile('/upload/sms', {'user_id': userId}, bytes, filename) as Map<String, dynamic>;
    }
    return await client.post('/upload/sms', {'user_id': userId, 'raw_text': ?rawText}) as Map<String, dynamic>;
  }

  Future<List<Map<String, dynamic>>> uploadStatement(
    String userId,
    List<int> bytes,
    String filename,
    String password,
  ) async =>
      ((await client.postFile('/upload/statement', {'user_id': userId, 'password': password}, bytes, filename)
                  as Map<String, dynamic>)['transactions']
              as List)
          .cast<Map<String, dynamic>>();

  Future<Map<String, dynamic>> confirmUpload(
    String userId,
    List<dynamic> transactions, {
    List<dynamic>? billRecords,
    double requestedAmount = 15000,
  }) async {
    return await client.post('/upload/confirm', {
          'user_id': userId,
          'transactions': transactions,
          'bill_records': billRecords ?? [],
          'requested_amount_bdt': requestedAmount,
        })
        as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> aiHealth() async => await client.get('/health/ai') as Map<String, dynamic>;

  Future<Map<String, dynamic>> exportMe() async => await client.get('/me/export') as Map<String, dynamic>;

  Future<void> requestReview(String applicationId) =>
      client.post('/portal/borrower/applications/$applicationId/review-request');

  Future<void> deleteMe() => client.delete('/me');
}

/// The loan officer's side. Its session is separate from the borrower's and is not remembered.
class StaffApi {
  StaffApi(this.client);

  final ApiClient client;

  Future<Map<String, dynamic>> _open(String path, Object body) async {
    final session = await client.post(path, body) as Map<String, dynamic>;
    client.token = session['token'] as String;
    return session['account'] as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> login(String username, String password) =>
      _open('/portal/staff/login', {'username': username, 'password': password});

  Future<Map<String, dynamic>> demoLogin() => _open('/portal/staff/demo-login', {});

  Future<void> logout() async {
    await client.post('/portal/staff/logout');
    client.token = null;
  }

  Future<List<Map<String, dynamic>>> cases({required bool waiting}) async =>
      (await client.get('/portal/staff/applications${waiting ? '?status=needs_review' : ''}') as List)
          .cast<Map<String, dynamic>>();

  Future<Map<String, dynamic>> evidence(String id) async =>
      await client.get('/portal/staff/applications/$id/evidence') as Map<String, dynamic>;

  Future<List<Map<String, dynamic>>> reviews(String id) async =>
      (await client.get('/portal/staff/applications/$id/reviews') as List).cast<Map<String, dynamic>>();

  Future<void> addReview(String id, String outcome, String note) =>
      client.post('/portal/staff/applications/$id/reviews', {'outcome': outcome, 'note': note});

  Future<Map<String, dynamic>> brief(String id) async =>
      await client.post('/portal/staff/ai/applications/$id/brief') as Map<String, dynamic>;
}
