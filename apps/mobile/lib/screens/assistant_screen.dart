import 'package:flutter/material.dart';

import '../design/theme.dart';
import '../state/app_state.dart';
import '../widgets/common.dart';
import 'scaffold.dart';

/// Questions about the borrower's own score, answered by the AI on the server.
class AssistantScreen extends StatefulWidget {
  const AssistantScreen({super.key, required this.state});

  final AppState state;

  @override
  State<AssistantScreen> createState() => _AssistantScreenState();
}

class _AssistantScreenState extends State<AssistantScreen> {
  final _messages = <({bool mine, String text, String sources})>[];
  final _input = TextEditingController();
  final _scroll = ScrollController();
  bool _busy = false;

  AppState get s => widget.state;

  @override
  void dispose() {
    _input.dispose();
    _scroll.dispose();
    super.dispose();
  }

  void _toEnd() => WidgetsBinding.instance.addPostFrameCallback((_) {
    if (_scroll.hasClients) _scroll.jumpTo(_scroll.position.maxScrollExtent);
  });

  Future<void> _ask(String question) async {
    final text = question.trim();
    if (text.isEmpty || _busy) return;
    final history = [
      for (final m in _messages)
        {'role': m.mine ? 'user' : 'assistant', 'content': m.text.length > 1000 ? m.text.substring(0, 1000) : m.text},
    ];
    setState(() {
      _messages.add((mine: true, text: text, sources: ''));
      _input.clear();
      _busy = true;
    });
    _toEnd();
    try {
      final reply = await s.api.ask(text, history, s.lang);
      if (!mounted) return;
      final sources = (reply['sources'] as List? ?? []).map((source) => (source as Map)['title']).join(', ');
      setState(() => _messages.add((mine: false, text: reply['answer'] as String, sources: sources)));
    } catch (e) {
      if (!mounted) return;
      setState(() => _messages.removeLast());
      _input.text = text;
      showError(context, s, e);
    } finally {
      if (mounted) setState(() => _busy = false);
      _toEnd();
    }
  }

  Widget _bubble(String text, {bool mine = false, String sources = ''}) => Align(
    alignment: mine ? Alignment.centerRight : Alignment.centerLeft,
    child: Container(
      margin: const EdgeInsets.symmetric(vertical: TSpace.xs),
      padding: const EdgeInsets.all(TSpace.md),
      constraints: const BoxConstraints(maxWidth: 420),
      decoration: BoxDecoration(
        color: mine ? TColor.ink : TColor.lightTint,
        borderRadius: BorderRadius.circular(TRadius.lg),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(text, style: TextStyle(color: mine ? TColor.lightOnBrand : TColor.ink)),
          if (sources.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(top: TSpace.sm),
              child: Text(
                '${s.t('assistant_related')}: $sources',
                style: const TextStyle(color: TColor.lightTextMuted, fontSize: TType.bodySmall),
              ),
            ),
        ],
      ),
    ),
  );

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: s,
    builder: (context, _) => TLScaffold(
      state: s,
      title: s.t('assistant_title'),
      body: !s.aiAvailable
          ? Padding(padding: const EdgeInsets.all(TSpace.lg), child: Text(s.t('assistant_unavailable')))
          : Column(
              children: [
                Expanded(
                  child: ListView(
                    controller: _scroll,
                    padding: const EdgeInsets.all(TSpace.lg),
                    children: [
                      Text(s.t('assistant_intro'), style: const TextStyle(color: TColor.lightTextMuted)),
                      const SizedBox(height: TSpace.md),
                      _bubble(s.t('assistant_hello')),
                      if (_messages.isEmpty)
                        for (final key in const ['assistant_q1', 'assistant_q2', 'assistant_q3'])
                          Align(
                            alignment: Alignment.centerLeft,
                            child: Padding(
                              padding: const EdgeInsets.only(top: TSpace.sm),
                              child: OutlinedButton(
                                key: Key(key),
                                onPressed: () => _ask(s.t(key)),
                                child: Text(s.t(key)),
                              ),
                            ),
                          ),
                      for (final m in _messages) _bubble(m.text, mine: m.mine, sources: m.sources),
                      if (_busy)
                        Padding(
                          padding: const EdgeInsets.all(TSpace.sm),
                          child: Text(s.t('assistant_thinking'), style: const TextStyle(color: TColor.lightTextMuted)),
                        ),
                      const SizedBox(height: TSpace.md),
                      Text(
                        s.t('assistant_note'),
                        style: const TextStyle(color: TColor.lightTextMuted, fontSize: TType.bodySmall),
                      ),
                    ],
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.all(TSpace.md),
                  child: Row(
                    children: [
                      Expanded(
                        child: TextField(
                          key: const Key('assistant_input'),
                          controller: _input,
                          minLines: 1,
                          maxLines: 3,
                          maxLength: 600,
                          textInputAction: TextInputAction.send,
                          onSubmitted: _ask,
                          decoration: InputDecoration(hintText: s.t('assistant_placeholder'), counterText: ''),
                        ),
                      ),
                      const SizedBox(width: TSpace.sm),
                      IconButton.filled(
                        key: const Key('assistant_send'),
                        tooltip: s.t('send'),
                        style: IconButton.styleFrom(
                          backgroundColor: TColor.ink,
                          fixedSize: const Size.square(TLayout.buttonHeight),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(TRadius.md)),
                        ),
                        icon: const Icon(Icons.send, color: TColor.lightOnBrand),
                        onPressed: _busy ? null : () => _ask(_input.text),
                      ),
                    ],
                  ),
                ),
              ],
            ),
    ),
  );
}
