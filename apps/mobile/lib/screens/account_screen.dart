import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../api/api_client.dart';
import '../design/theme.dart';
import '../l10n.dart';
import '../router.dart';
import '../state/app_state.dart';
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
  final _profile = <String, String>{};
  bool _busy = false;
  bool _more = false;
  String? _error;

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
      (!widget.register || _profile.length == 3);

  Future<void> _enter(Future<void> Function() open) async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await open();
      if (mounted) context.go(Routes.dashboard);
    } on ApiException catch (e) {
      _error = switch (e.status) {
        401 => 'login_invalid',
        409 => 'username_taken',
        _ => e.l10nKey,
      };
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  void _submit() =>
      _enter(() => s.enterAccount(_username.text.trim(), _password.text, profile: widget.register ? _profile : null));

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: s,
    builder: (context, _) {
      final register = widget.register;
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
            if (register) ProfileFields(state: s, profile: _profile, onChanged: () => setState(() {})),
            if (register) PrivacyLink(state: s),
            if (_error != null)
              Padding(
                padding: const EdgeInsets.only(top: TSpace.md),
                child: Text(
                  s.t(_error!),
                  key: const Key('account_error'),
                  style: const TextStyle(color: TColor.bad),
                ),
              ),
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
                    onTap: _busy ? null : () => _enter(() => s.enterSample('moon')),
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
                        onTap: _busy ? null : () => _enter(() => s.enterSample(key)),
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
