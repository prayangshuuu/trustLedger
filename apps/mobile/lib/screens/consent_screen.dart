import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../design/theme.dart';
import '../router.dart';
import '../state/app_state.dart';
import '../widgets/common.dart';
import 'privacy_screen.dart';
import 'scaffold.dart';

List<String> consentSources(AppState s) => [
  'sms',
  'bills',
  'recharge',
  'ocr',
  if (s.bankOffered) 'bank',
  'bhorsha',
  'farm',
];

bool sourceWorks(AppState s, String source) =>
    !(source == 'ocr' && !s.ocrAvailable) && !(source == 'bhorsha' && !s.bhorshaAvailable);

class ConsentScreen extends StatefulWidget {
  const ConsentScreen({super.key, required this.state});

  final AppState state;

  @override
  State<ConsentScreen> createState() => _ConsentScreenState();
}

class _ConsentScreenState extends State<ConsentScreen> {
  late Set<String> _selected;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _selected = {...widget.state.consents};
  }

  Future<void> _continue() async {
    setState(() => _busy = true);
    final s = widget.state;
    try {
      await s.saveConsents(_selected);
      if (!mounted) return;
      final hasData =
          _selected.contains('sms') ||
          _selected.contains('ocr') ||
          _selected.contains('bills') ||
          _selected.contains('bank') ||
          _selected.contains('farm');
      context.push(hasData ? Routes.connect : Routes.processing);
    } catch (e) {
      if (mounted) showError(context, s, e, onRetry: _continue);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.state;
    return ListenableBuilder(
      listenable: s,
      builder: (context, _) => TLScaffold(
        state: s,
        title: s.t('consent_title'),
        body: ListView(
          padding: const EdgeInsets.all(TSpace.lg),
          children: [
            Text(s.t('consent_intro'), style: const TextStyle(fontSize: TType.body)),
            const SizedBox(height: TSpace.md),
            Sheet(
              children: [
                for (final src in consentSources(s))
                  SwitchListTile(
                    key: Key('consent_$src'),
                    title: Text(s.t('src_$src')),
                    subtitle: Text(s.t(sourceWorks(s, src) ? 'src_${src}_d' : '${src}_unavailable')),
                    value: _selected.contains(src),
                    onChanged: !sourceWorks(s, src)
                        ? null
                        : (on) => setState(() => on ? _selected.add(src) : _selected.remove(src)),
                  ),
              ],
            ),
            PrivacyLink(state: s),
          ],
        ),
        bottom: FilledButton(
          key: const Key('consent_continue'),
          onPressed: _busy || _selected.isEmpty ? null : _continue,
          child: _busy ? const CircularProgressIndicator(color: TColor.lightOnBrand) : Text(s.t('continue')),
        ),
      ),
    );
  }
}
