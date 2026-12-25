import 'package:flutter/foundation.dart';

import '../api/api_client.dart';
import '../api/trustledger_api.dart';
import '../l10n.dart';
import '../platform/web_bridge.dart';
import 'biometrics.dart';

const _apiBaseDefine = String.fromEnvironment('API_BASE_URL', defaultValue: '');
const apiKey = String.fromEnvironment('API_KEY', defaultValue: 'dev-key');

const liveUrl = 'https://trustledger.dipanwitamaitra.com';

/// API origin: the live site, unless API_BASE_URL names another server. In a browser the page's own
/// origin is used, because the API serves the web app.
String resolveApiBase() {
  if (kIsWeb && _apiBaseDefine.isEmpty) {
    return Uri.base.origin;
  }
  return _apiBaseDefine.isEmpty ? liveUrl : _apiBaseDefine;
}

const _kUser = 'tl.user';
const _kPersona = 'tl.persona';
const _kAmount = 'tl.amount';
const _kLang = 'tl.lang';
const _kToken = 'tl.session';
const _kDraft = 'tl.draft';
const _kSample = 'tl.demo';

enum Source { statement, sms, bank, till }

/// App-wide state (language, borrower identity, latest decision, loan).
///
/// The 12-hour session is kept in the phone's encrypted storage (or the browser tab), so the app
/// opens signed in. Uploaded records stay in memory.
class AppState extends ChangeNotifier {
  AppState({TrustLedgerApi? api, Biometrics? biometrics})
    : api = api ?? TrustLedgerApi(ApiClient(baseUrl: resolveApiBase())),
      biometrics = biometrics ?? Biometrics() {
    this.api.client.onExpired = signOut;
  }

  final TrustLedgerApi api;
  final Biometrics biometrics;
  String lang = 'bn';
  String? userId;
  String? personaKey;
  String? group;
  Set<String> consents = {};
  List<String> sms = [];
  Map<String, dynamic>? lastDocument;
  List<Map<String, dynamic>> extractedTransactions = [];
  List<Map<String, dynamic>> extractedBills = [];
  Map<String, dynamic>? farm; // POST /farm/assess response
  Map<String, dynamic>? lastDataQuality;
  Map<String, dynamic>? result; // POST /apply response (or a restored equivalent)
  Map<String, dynamic>? loan;
  double amount = 15000;
  String? draftId;

  // What this server offers (GET /portal/config)
  bool configLoaded = false;
  bool demoEnabled = false; // a demo server: sample people instead of accounts
  bool demoLogins = false;
  bool demoStaff = false;
  bool sampleSession = false; // signed in with a one-click sample account
  bool aiAvailable = false;
  bool bankAvailable = false;
  bool tillAvailable = false;
  bool externalAi = false;
  bool hostedAbroad = false;
  String? privacyContact;
  bool bhorshaAvailable = true;
  bool ocrAvailable = true;
  final _imported = <Source, List<Map<String, dynamic>>>{};

  /// The loan officer's session, separate from the borrower's.
  late final staff = StaffApi(api.client.separate());
  Map<String, dynamic>? officer;

  /// A real or sample account on the live server, as opposed to a person picked on a demo server.
  bool get hasAccount => hasSession && !demoEnabled && personaKey == 'real_user';

  /// A made-up borrower, who may also play the lender's part of a loan.
  bool get isSampleBorrower => userId != null && (sampleSession || personaKey != 'real_user');

  bool get bankOffered => bankAvailable || tillAvailable || sampleSession || consents.contains('bank');

  Future<void> loadConfig() async {
    final config = await api.config();
    demoEnabled = config['demo_mode'] == true;
    demoLogins = config['demo_logins'] == true;
    demoStaff = config['demo_staff'] == true;
    aiAvailable = config['ai_available'] == true;
    bankAvailable = config['bank_available'] == true;
    tillAvailable = config['till_available'] == true;
    externalAi = config['external_ai'] == true;
    hostedAbroad = config['hosted_abroad'] == true;
    privacyContact = config['privacy_contact'] as String?;
    bhorshaAvailable = config['bhorsha_available'] == true;
    ocrAvailable = config['ocr_available'] == true;
    api.client.apiKey = demoEnabled ? apiKey : '';
    configLoaded = true;
    notifyListeners();
  }

  /// A new import replaces only its own source. A payment seen in two sources counts once.
  void setTransactions(Source source, List<Map<String, dynamic>> rows) {
    _imported[source] = rows;
    final seen = <Object?>{};
    extractedTransactions = [
      for (final from in Source.values)
        for (final tx in _imported[from] ?? const <Map<String, dynamic>>[])
          if (tx['txn_id'] == null || seen.add(tx['txn_id'])) tx,
    ];
    notifyListeners();
  }

  /// Statements cover one period each, so several add up.
  void addStatement(List<Map<String, dynamic>> rows) {
    final known = _imported[Source.statement] ?? [];
    final hashes = {for (final tx in known) tx['raw_hash']};
    setTransactions(Source.statement, [...known, ...rows.where((tx) => !hashes.contains(tx['raw_hash']))]);
  }

  int importedCount(Source source) => _imported[source]?.length ?? 0;

  void _resetData() {
    result = null;
    loan = null;
    draftId = null;
    sms = [];
    lastDocument = null;
    extractedTransactions = [];
    _imported.clear();
    extractedBills = [];
    farm = null;
    lastDataQuality = null;
  }

  /// The last sign-in step: a fingerprint or face check on this phone.
  Future<void> finishSignIn({required String username, required String ticket, required String challenge}) async {
    final proof = await biometrics.sign(account: username.toLowerCase(), challenge: challenge, prompt: t('bio_title'));
    await _openSession(await api.finishSignIn(ticket, proof.publicKey, proof.signature));
  }

  Future<void> enterSample(String persona) async => _openSession(await api.demoLogin(persona), sample: true);

  Future<void> _openSession(String id, {bool sample = false}) async {
    userId = id;
    personaKey = 'real_user';
    sampleSession = sample;
    group = null;
    amount = 15000;
    _resetData();
    _persist();
    final me = await refreshProfile();
    final latest = me['latest_decision'] as Map<String, dynamic>?;
    if (latest != null) await restoreDecision(latest);
    notifyListeners();
  }

  void startApplication(String id, double requested) {
    _resetData();
    amount = requested;
    draftId = id;
    _persist();
    notifyListeners();
  }

  String t(String key) => tr(key, lang);

  bool get hasSession => userId != null && api.client.token != null;

  void toggleLanguage() {
    lang = lang == 'bn' ? 'en' : 'bn';
    sessionSet(_kLang, lang);
    notifyListeners();
  }

  Future<void> selectPersona(Map<String, dynamic> persona) async {
    userId = persona['user_id'] as String;
    personaKey = persona['key'] as String;
    group = persona['group'] as String?;
    amount = switch (personaKey) {
      'moon' => 15000,
      'student' => 5000,
      _ => 8000,
    };
    sampleSession = false;
    _resetData();
    await api.startSession(userId!);
    _persist();
    await refreshProfile();
  }

  Future<void> startRealSession({
    String? phone,
    String gender = 'F',
    String region = 'urban',
    String division = 'Dhaka',
  }) async {
    final resp = await api.registerUser(phone: phone, gender: gender, region: region, division: division);
    userId = resp['user_id'] as String;
    personaKey = 'real_user';
    group = '${gender}_$region';
    amount = 15000;
    sampleSession = false;
    _resetData();
    _persist();
    await refreshProfile();
  }

  Future<Map<String, dynamic>> confirmAndExtract() async {
    final res = await api.confirmUpload(
      userId!,
      extractedTransactions,
      billRecords: extractedBills,
      requestedAmount: amount,
    );
    lastDataQuality = res['data_quality'] as Map<String, dynamic>?;
    notifyListeners();
    return res;
  }

  void _persist() {
    sessionSet(_kUser, userId);
    sessionSet(_kPersona, personaKey);
    sessionSet(_kAmount, userId == null ? null : amount.toString());
    sessionSet(_kToken, userId == null ? null : api.client.token);
    sessionSet(_kDraft, draftId);
    sessionSet(_kSample, userId != null && sampleSession ? '1' : null);
  }

  /// What was kept on the phone. No network, so the app can open straight away.
  Future<void> restoreSession() async {
    await loadSession();
    lang = sessionGet(_kLang) ?? lang;
    userId = sessionGet(_kUser);
    if (userId == null) return;
    personaKey = sessionGet(_kPersona);
    amount = double.tryParse(sessionGet(_kAmount) ?? '') ?? amount;
    draftId = sessionGet(_kDraft);
    sampleSession = sessionGet(_kSample) != null;
    api.client.token = sessionGet(_kToken);
    if (api.client.token == null) signOut();
  }

  /// Brings the server's side up to date. An expired session signs out by itself.
  Future<void> refresh() async {
    try {
      await loadConfig();
      if (!hasSession) return;
      final me = await refreshProfile();
      final latest = me['latest_decision'] as Map<String, dynamic>?;
      if (latest != null && draftId == null && result == null) await restoreDecision(latest);
      notifyListeners();
    } on ApiException catch (e) {
      if (e.status == 403 || e.status == 404) signOut();
    }
  }

  Future<void> restoreDecision(Map<String, dynamic> latest) async {
    final explain = await api.explain(latest['decision_id'] as String);
    loan = null;
    final asked = latest['amount_bdt'];
    if (asked is num) amount = asked.toDouble();
    final reasons = (explain['reasons'] as List).cast<Map<String, dynamic>>();
    final status = latest['status'] as String? ?? (latest['approved'] == true ? 'approved' : 'rejected');
    result = {
      'status': status == 'disbursed' || status == 'repaid' ? 'approved' : status,
      'trace': <dynamic>[],
      'summary_bn': explain['summary_bn'],
      'grounded_tips': [
        if ((explain['grounded_tips'] as List? ?? []).isNotEmpty)
          ...(explain['grounded_tips'] as List).cast<Map<String, dynamic>>()
        else
          for (final tip in (explain['tips'] as List).cast<String>()) {'feature': '', 'text': tip, 'source': null},
      ],
      'decision': {
        ...latest,
        'band': explain['band'] ?? latest['band'],
        'score': explain['score'] ?? latest['score'],
        'reasons': reasons,
        'good': explain['good'],
        'bad': explain['bad'],
        'tips': explain['tips'],
      },
    };
    if (latest['application_id'] != null && (status == 'disbursed' || status == 'repaid')) {
      await refreshLoan();
    }
  }

  Future<Map<String, dynamic>> refreshProfile() async {
    final me = await api.me();
    consents = (me['consents'] as List).cast<String>().toSet();
    group = me['group'] as String? ?? group;
    notifyListeners();
    return me;
  }

  Future<void> saveConsents(Set<String> wanted) async {
    for (final source in wanted.difference(consents)) {
      await api.grantConsent(userId!, source);
    }
    for (final source in consents.difference(wanted)) {
      await api.revokeConsent(source);
    }
    await refreshProfile();
  }

  Future<Map<String, dynamic>> runApply() async {
    // Only a demo server accepts raw SMS; elsewhere the reviewed transactions are already saved
    final demoSms = personaKey != 'real_user' && sms.isNotEmpty ? sms : null;
    result = await api.apply(userId!, amount, sms: demoSms, draft: draftId);
    if (decision != null) {
      draftId = null;
      _persist();
    }
    notifyListeners();
    return result!;
  }

  Map<String, dynamic>? get decision => result?['decision'] as Map<String, dynamic>?;

  String? get applicationId => decision?['application_id'] as String?;

  Future<void> refreshLoan() async {
    if (applicationId == null) return;
    loan = await api.loan(applicationId!);
    notifyListeners();
  }

  void signOut() {
    userId = null;
    personaKey = null;
    sampleSession = false;
    consents = {};
    _resetData();
    api.client.token = null;
    _persist();
    notifyListeners();
  }

  Future<void> deleteAll() async {
    await api.deleteMe();
    signOut();
  }
}
