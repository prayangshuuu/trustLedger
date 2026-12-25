import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../design/theme.dart';
import '../router.dart';
import '../state/app_state.dart';
import '../widgets/common.dart';
import 'scaffold.dart';

/// The full privacy notice. Open to everyone, signed in or not.
class PrivacyScreen extends StatelessWidget {
  const PrivacyScreen({super.key, required this.state});

  final AppState state;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: state,
    builder: (context, _) {
      final sections = {
        'notice_test_t': ['notice_test'],
        'notice_use_t': ['notice_use', 'notice_group'],
        'notice_sign_in_t': ['notice_sign_in'],
        'notice_where_t': [if (state.hostedAbroad) 'notice_abroad', if (state.externalAi) 'notice_ai', 'notice_farm'],
        'notice_keep_t': ['notice_keep'],
        'notice_rights_t': ['notice_rights'],
        if (state.privacyContact != null) 'notice_contact_t': ['notice_contact'],
      };
      return TLScaffold(
        state: state,
        title: state.t('notice_title'),
        body: ListView(
          padding: const EdgeInsets.all(TSpace.lg),
          children: [
            for (final MapEntry(key: title, value: lines) in sections.entries) ...[
              SectionHeader(state.t(title)),
              for (final line in lines)
                Padding(
                  padding: const EdgeInsets.only(bottom: TSpace.sm),
                  child: Text(
                    state.t(line).replaceFirst('{contact}', state.privacyContact ?? ''),
                    style: const TextStyle(fontSize: TType.body, height: 1.5),
                  ),
                ),
            ],
          ],
        ),
      );
    },
  );
}

/// Where data is processed, with a link to the notice. Shown before anyone shares data.
class PrivacyLink extends StatelessWidget {
  const PrivacyLink({super.key, required this.state});

  final AppState state;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      if (state.hostedAbroad)
        Padding(
          padding: const EdgeInsets.only(top: TSpace.md),
          child: Text(state.t('notice_abroad'), style: const TextStyle(color: TColor.lightTextMuted)),
        ),
      TextButton(
        key: const Key('privacy_link'),
        style: TextButton.styleFrom(padding: EdgeInsets.zero),
        onPressed: () => context.push(Routes.privacy),
        child: Text(state.t('notice_read')),
      ),
    ],
  );
}
