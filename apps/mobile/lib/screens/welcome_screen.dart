import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../design/theme.dart';
import '../router.dart';
import '../state/app_state.dart';
import '../widgets/common.dart';
import '../widgets/responsive.dart';
import '../widgets/score_meter.dart';

class WelcomeScreen extends StatefulWidget {
  const WelcomeScreen({super.key, required this.state});

  final AppState state;

  @override
  State<WelcomeScreen> createState() => _WelcomeScreenState();
}

class _WelcomeScreenState extends State<WelcomeScreen> {
  late Future<List<dynamic>> _personas;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _personas = widget.state.api.personas();
  }

  Future<void> _startReal() async {
    setState(() => _busy = true);
    try {
      await widget.state.startRealSession();
      if (!mounted) return;
      context.push(Routes.consent);
    } catch (e) {
      if (mounted) showError(context, widget.state, e, onRetry: _startReal);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _pick(Map<String, dynamic> persona) async {
    setState(() => _busy = true);
    try {
      await widget.state.selectPersona(persona);
      if (!mounted) return;
      context.push(Routes.consent);
    } catch (e) {
      if (mounted) showError(context, widget.state, e, onRetry: () => _pick(persona));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  /// Sample accounts, in a sheet over the page rather than on it.
  Future<void> _chooseSample() async {
    final s = widget.state;
    final picked = await showModalBottomSheet<Map<String, dynamic>>(
      context: context,
      isScrollControlled: true,
      builder: (sheet) => SafeArea(
        child: FutureBuilder<List<dynamic>>(
          future: _personas,
          builder: (_, snap) => ListView(
            shrinkWrap: true,
            padding: const EdgeInsets.fromLTRB(TSpace.lg, TSpace.xl, TSpace.lg, TSpace.lg),
            children: [
              Text(s.t('try_demo'), style: Theme.of(context).textTheme.titleLarge),
              Text(s.t('demo_mode'), style: const TextStyle(color: TColor.lightTextMuted)),
              const SizedBox(height: TSpace.sm),
              if (snap.hasError) ...[
                Text(s.t('err_network')),
                TextButton(
                  onPressed: () {
                    setState(() => _personas = s.api.personas());
                    Navigator.pop(sheet);
                  },
                  child: Text(s.t('retry')),
                ),
              ] else if (!snap.hasData)
                const Center(child: CircularProgressIndicator())
              else
                for (final p in snap.data!.cast<Map<String, dynamic>>()) ...[
                  const Divider(),
                  ListTile(
                    key: Key('persona_${p['key']}'),
                    contentPadding: EdgeInsets.zero,
                    title: Text(_personaName(p['key'] as String, s.lang)),
                    trailing: const Icon(Icons.arrow_forward, color: TColor.ink),
                    onTap: () => Navigator.pop(sheet, p),
                  ),
                ],
            ],
          ),
        ),
      ),
    );
    if (picked != null && mounted) await _pick(picked);
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.state;
    return ListenableBuilder(
      listenable: s,
      builder: (context, _) {
        final wide = MediaQuery.sizeOf(context).width >= 860;
        final bn = s.lang == 'bn';
        final intro = Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Semantics(
              header: true,
              child: Text(
                s.t('welcome_title'),
                style: TextStyle(
                  color: TColor.ink,
                  fontSize: (bn ? 34 : 38) * (wide ? 1.3 : 1),
                  height: bn ? 1.25 : 1.1,
                  fontWeight: TFont.semibold,
                ),
              ),
            ),
            const SizedBox(height: TSpace.md),
            Text(
              s.t('tagline'),
              style: const TextStyle(color: TColor.lightTextMuted, fontSize: TType.body + 1, height: 1.4),
            ),
            const SizedBox(height: TSpace.xl),
            FilledButton(
              key: const Key('use_own_data'),
              onPressed: _busy ? null : _startReal,
              child: Text(s.t('get_score')),
            ),
            const SizedBox(height: TSpace.sm),
            TextButton(
              key: const Key('try_demo_switch'),
              style: TextButton.styleFrom(
                foregroundColor: TColor.ink,
                minimumSize: const Size.fromHeight(48),
                textStyle: const TextStyle(fontFamily: TFont.bangla, fontSize: TType.body, fontWeight: TFont.semibold),
              ),
              onPressed: _busy ? null : _chooseSample,
              child: Text(s.t('try_demo')),
            ),
          ],
        );
        final example = Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(s.t('score_preview'), style: const TextStyle(color: TColor.lightTextMuted)),
            const SizedBox(height: TSpace.sm),
            ScoreMeter(score: 691, label: s.t('band_Good'), color: TColor.bandGood, lang: s.lang, compact: true),
          ],
        );
        return Scaffold(
          backgroundColor: TColor.lightBackground,
          body: SafeArea(
            child: PageColumn(
              maxWidth: wide ? 1000 : TLayout.contentMaxWidth,
              child: ListView(
                padding: const EdgeInsets.all(TSpace.xl),
                children: [
                  Row(
                    children: [
                      const Icon(Icons.menu_book_rounded, color: TColor.cover, size: 24, semanticLabel: 'TrustLedger'),
                      const SizedBox(width: TSpace.sm),
                      Expanded(
                        child: Text(
                          s.t('app_name'),
                          style: const TextStyle(
                            color: TColor.ink,
                            fontSize: TType.title + 2,
                            fontWeight: TFont.semibold,
                          ),
                        ),
                      ),
                      LangToggle(state: s),
                    ],
                  ),
                  SizedBox(height: wide ? 112 : TSpace.xxxl),
                  if (wide)
                    Row(
                      children: [
                        Expanded(child: intro),
                        const SizedBox(width: 96),
                        Expanded(child: example),
                      ],
                    )
                  else ...[
                    intro,
                    const SizedBox(height: TSpace.xxxl),
                    example,
                  ],
                ],
              ),
            ),
          ),
        );
      },
    );
  }
}

String _personaName(String key, String lang) => switch ((key, lang)) {
  ('moon', 'bn') => 'মুন, পোশাক শ্রমিক',
  ('student', 'bn') => 'রাফি, ছাত্র ও ফ্রিল্যান্সার',
  ('homemaker', 'bn') => 'রিনা, গৃহিণী (ভরসা সম্পন্ন)',
  ('newcomer', 'bn') => 'মিতু, নতুন (কোনো ইতিহাস নেই)',
  ('moon', _) => 'Moon, garment worker',
  ('student', _) => 'Rafi, student and freelancer',
  ('homemaker', _) => 'Rina, homemaker (Bhorsha done)',
  _ => 'Mitu, newcomer (no history)',
};
