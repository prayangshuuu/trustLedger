import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';

import '../api/api_client.dart';
import '../design/theme.dart';
import '../l10n.dart';
import '../router.dart';
import '../state/app_state.dart';
import '../state/biometrics.dart';
import '../widgets/common.dart';
import 'privacy_screen.dart';
import 'scaffold.dart';

const _choices = {
  'gender': {'F': 'woman', 'M': 'man'},
  'region': {'urban': 'urban', 'rural': 'rural'},
  'division': {
    'Barishal': 'Barishal',
    'Chattogram': 'Chattogram',
    'Dhaka': 'Dhaka',
    'Khulna': 'Khulna',
    'Mymensingh': 'Mymensingh',
    'Rajshahi': 'Rajshahi',
    'Rangpur': 'Rangpur',
    'Sylhet': 'Sylhet',
  },
};

/// Gender, area and division: used for fairness checks, never by the scoring model.
class ProfileFields extends StatelessWidget {
  const ProfileFields({super.key, required this.state, required this.profile, required this.onChanged});

  final AppState state;
  final Map<String, String> profile;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) => Column(
    children: [
      for (final MapEntry(key: field, value: options) in _choices.entries)
        Padding(
          padding: const EdgeInsets.only(top: TSpace.md),
          child: DropdownButtonFormField<String>(
            isExpanded: true,
            key: Key('profile_$field'),
            initialValue: profile[field],
            decoration: InputDecoration(labelText: state.t(field)),
            items: [
              for (final MapEntry(key: value, value: label) in options.entries)
                DropdownMenuItem(value: value, child: Text(state.t(label))),
            ],
            onChanged: (value) {
              profile[field] = value!;
              onChanged();
            },
          ),
        ),
    ],
  );
}

class AccountScreen extends StatefulWidget {
  const AccountScreen({super.key, required this.state, this.register = false});

  final AppState state;
  final bool register;

  @override
  State<AccountScreen> createState() => _AccountScreenState();
}

class _AccountScreenState extends State<AccountScreen> {
  final _username = TextEditingController();
  final _password = TextEditingController();
  final _email = TextEditingController();
  final _code = TextEditingController();
  final _profile = <String, String>{};
  bool _busy = false;
  bool _more = false;
  String? _error;
  String? _note;

  /// The server's last reply: which step comes next, and the ticket that links the steps.
  Map<String, dynamic>? _step;

  AppState get s => widget.state;

  @override
  void initState() {
    super.initState();
    if (!s.configLoaded) _connect();
  }

  @override
  void dispose() {
    _username.dispose();
    _password.dispose();
    _email.dispose();
    _code.dispose();
    super.dispose();
  }

  Future<void> _connect() async {
    try {
      await s.loadConfig();
    } catch (e) {
      if (mounted) showError(context, s, e, onRetry: _connect);
    }
  }

  bool get _valid =>
      RegExp(r'^[A-Za-z0-9][A-Za-z0-9_.@+-]{2,79}$').hasMatch(_username.text.trim()) &&
      _password.text.length >= (widget.register ? 12 : 1) &&
      (!_askEmail || RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$').hasMatch(_email.text.trim())) &&
      (!widget.register || _profile.length == 3);

  bool get _askEmail => widget.register || _step?['step'] == 'email';

  Future<void> _attempt(Future<void> Function() work) async {
    setState(() {
      _busy = true;
      _error = null;
      _note = null;
    });
    try {
      await work();
    } on BiometricException catch (e) {
      _error = e.l10nKey;
    } on ApiException catch (e) {
      _error =
          const {
            'username_taken': 'username_taken',
            'email_taken': 'email_taken',
            'wrong_code': 'code_wrong',
            'biometric_failed': 'bio_failed',
          }[e.message] ??
          const {401: 'login_invalid', 410: 'step_expired', 429: 'try_later', 503: 'mail_failed'}[e.status] ??
          e.l10nKey;
      if (e.status == 410 || e.status == 409) _step = null;
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _enterSample(String persona) => _attempt(() async {
    await s.enterSample(persona);
    if (mounted) context.go(Routes.dashboard);
  });

  Future<void> _submit() => _attempt(() async {
    _step = await s.api.startSignIn({
      'username': _username.text.trim(),
      'password': _password.text,
      'lang': s.lang,
      if (_askEmail) 'email': _email.text.trim(),
      if (widget.register) ..._profile,
    }, register: widget.register);
    _code.clear();
  });

  Future<void> _checkCode() async {
    await _attempt(() async => _step = {..._step!, ...await s.api.checkCode(_step!['ticket'] as String, _code.text)});
    if (mounted && _step?['step'] == 'biometric') await _finish();
  }

  Future<void> _resend() => _attempt(() async {
    await s.api.resendCode(_step!['ticket'] as String);
    _note = 'code_resent';
  });

  Future<void> _finish() => _attempt(() async {
    await s.finishSignIn(
      username: _username.text.trim(),
      ticket: _step!['ticket'] as String,
      challenge: _step!['challenge'] as String,
    );
    if (mounted) context.go(Routes.dashboard);
  });

  Widget _errorText() => Padding(
    padding: const EdgeInsets.only(top: TSpace.md),
    child: Text(
      s.t(_error!),
      key: const Key('account_error'),
      style: const TextStyle(color: TColor.bad),
    ),
  );

  Widget _restart() => TextButton(
    key: const Key('start_again'),
    onPressed: _busy
        ? null
        : () => setState(() {
            _step = null;
            _error = null;
          }),
    child: Text(s.t('start_again')),
  );

  List<Widget> _codeStep() => [
    Text(
      s.t('code_sent').replaceFirst('{email}', _step!['email'] as String? ?? ''),
      style: const TextStyle(color: TColor.lightTextMuted),
    ),
    const SizedBox(height: TSpace.lg),
    TextField(
      key: const Key('code'),
      controller: _code,
      autofocus: true,
      keyboardType: TextInputType.number,
      autofillHints: const [AutofillHints.oneTimeCode],
      inputFormatters: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(6)],
      style: const TextStyle(fontSize: 24, letterSpacing: 6),
      decoration: InputDecoration(labelText: s.t('code')),
      onChanged: (_) => setState(() {}),
      onSubmitted: (_) => _code.text.length == 6 && !_busy ? _checkCode() : null,
    ),
    if (_error != null) _errorText(),
    if (_note != null)
      Padding(
        padding: const EdgeInsets.only(top: TSpace.md),
        child: Text(s.t(_note!), style: const TextStyle(color: TColor.lightTextMuted)),
      ),
    const SizedBox(height: TSpace.lg),
    FilledButton(
      key: const Key('code_submit'),
      onPressed: _code.text.length == 6 && !_busy ? _checkCode : null,
      child: Text(s.t('continue')),
    ),
    TextButton(key: const Key('code_resend'), onPressed: _busy ? null : _resend, child: Text(s.t('code_resend'))),
    _restart(),
  ];

  List<Widget> _biometricStep() => [
    Text(s.t('bio_note'), style: const TextStyle(color: TColor.lightTextMuted)),
    if (_error != null) _errorText(),
    const SizedBox(height: TSpace.lg),
    FilledButton.icon(
      key: const Key('biometric'),
      icon: const Icon(Icons.fingerprint),
      onPressed: _busy ? null : _finish,
      label: Text(s.t('bio_button')),
    ),
    _restart(),
  ];

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: s,
    builder: (context, _) {
      final register = widget.register;
      final step = _step?['step'];
      if (step == 'code' || step == 'biometric') {
        return TLScaffold(
          state: s,
          title: s.t(step == 'code' ? 'code_title' : 'bio_title'),
          body: ListView(
            padding: const EdgeInsets.all(TSpace.lg),
            children: step == 'code' ? _codeStep() : _biometricStep(),
          ),
        );
      }
      return TLScaffold(
        state: s,
        title: s.t(register ? 'create_account' : 'sign_in'),
        body: ListView(
          padding: const EdgeInsets.all(TSpace.lg),
          children: [
            Text(
              s.t(register ? 'register_intro' : 'login_intro'),
              style: const TextStyle(color: TColor.lightTextMuted),
            ),
            const SizedBox(height: TSpace.lg),
            TextField(
              key: const Key('username'),
              controller: _username,
              autocorrect: false,
              autofillHints: const [AutofillHints.username],
              textInputAction: TextInputAction.next,
              decoration: InputDecoration(labelText: s.t('username')),
              onChanged: (_) => setState(() {}),
            ),
            const SizedBox(height: TSpace.md),
            TextField(
              key: const Key('password'),
              controller: _password,
              obscureText: true,
              autofillHints: [register ? AutofillHints.newPassword : AutofillHints.password],
              decoration: InputDecoration(
                labelText: s.t('password'),
                helperText: register ? s.t('password_hint') : null,
              ),
              onChanged: (_) => setState(() {}),
              onSubmitted: (_) => _valid && !_busy ? _submit() : null,
            ),
            if (_askEmail)
              Padding(
                padding: const EdgeInsets.only(top: TSpace.md),
                child: TextField(
                  key: const Key('email'),
                  controller: _email,
                  autocorrect: false,
                  keyboardType: TextInputType.emailAddress,
                  autofillHints: const [AutofillHints.email],
                  decoration: InputDecoration(
                    labelText: s.t('email'),
                    helperText: s.t(register ? 'email_hint' : 'email_add'),
                    helperMaxLines: 2,
                  ),
                  onChanged: (_) => setState(() {}),
                ),
              ),
            if (register) ProfileFields(state: s, profile: _profile, onChanged: () => setState(() {})),
            if (register) PrivacyLink(state: s),
            if (_error != null) _errorText(),
            const SizedBox(height: TSpace.lg),
            FilledButton(
              key: const Key('account_submit'),
              onPressed: _valid && !_busy ? _submit : null,
              child: Text(s.t(register ? 'create_account' : 'sign_in')),
            ),
            TextButton(
              key: const Key('account_switch'),
              onPressed: _busy ? null : () => context.pushReplacement(register ? Routes.login : Routes.register),
              child: Text(s.t(register ? 'sign_in' : 'create_account')),
            ),
            if (!register && s.demoLogins) ...[
              const SizedBox(height: TSpace.lg),
              Text(s.t('demo_sign_in'), style: const TextStyle(color: TColor.lightTextMuted)),
              Sheet(
                children: [
                  ListTile(
                    key: const Key('sample_borrower'),
                    title: Text(s.t('demo_borrower')),
                    subtitle: Text(s.t('demo_borrower_note')),
                    trailing: const Icon(Icons.arrow_forward, color: TColor.ink),
                    onTap: _busy ? null : () => _enterSample('moon'),
                  ),
                  if (s.demoStaff)
                    ListTile(
                      key: const Key('sample_officer'),
                      title: Text(s.t('demo_officer')),
                      subtitle: Text(s.t('demo_officer_note').split(' (').first),
                      trailing: const Icon(Icons.arrow_forward, color: TColor.ink),
                      onTap: _busy ? null : () => context.push('${Routes.officer}?sample=1'),
                    ),
                  if (_more)
                    for (final key in const ['student', 'homemaker', 'newcomer'])
                      ListTile(
                        key: Key('sample_$key'),
                        title: Text(personaName(key, s.lang)),
                        trailing: const Icon(Icons.arrow_forward, color: TColor.ink),
                        onTap: _busy ? null : () => _enterSample(key),
                      ),
                ],
              ),
              if (!_more)
                TextButton(
                  key: const Key('other_samples'),
                  onPressed: () => setState(() => _more = true),
                  child: Text(s.t('other_samples')),
                ),
            ],
            if (!register)
              TextButton(
                key: const Key('staff_portal'),
                onPressed: () => context.push(Routes.officer),
                child: Text(s.t('staff_portal')),
              ),
          ],
        ),
      );
    },
  );
}
