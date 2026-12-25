import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../design/theme.dart';
import '../router.dart';
import '../state/app_state.dart';
import '../widgets/common.dart';
import '../widgets/responsive.dart';

/// Shared page frame: title, language toggle and settings.
class TLScaffold extends StatelessWidget {
  const TLScaffold({
    super.key,
    required this.state,
    required this.title,
    required this.body,
    this.bottom,
    this.maxWidth,
  });

  final AppState state;
  final String title;
  final Widget body;
  final Widget? bottom;

  /// Width of the page in a desktop window.
  final double? maxWidth;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        leading: !context.canPop() && state.hasAccount
            ? IconButton(
                key: const Key('go_dashboard'),
                icon: const Icon(Icons.home_outlined),
                tooltip: state.t('my_dashboard'),
                onPressed: () => context.go(Routes.dashboard),
              )
            : null,
        title: Semantics(
          header: true,
          child: FittedBox(fit: BoxFit.scaleDown, child: Text(title)),
        ),
        actions: [
          LangToggle(state: state),
          if (state.userId != null)
            IconButton(
              key: const Key('open_settings'),
              icon: const Icon(Icons.settings_outlined),
              tooltip: state.t('settings'),
              onPressed: () => context.push(Routes.settings),
            ),
        ],
      ),
      body: SafeArea(
        child: PageColumn(maxWidth: maxWidth ?? TLayout.contentMaxWidth, child: body),
      ),
      bottomNavigationBar: bottom == null
          ? null
          : SafeArea(
              child: PageColumn(
                fill: false,
                maxWidth: maxWidth ?? TLayout.contentMaxWidth,
                child: Padding(padding: const EdgeInsets.all(TSpace.lg), child: bottom),
              ),
            ),
    );
  }
}
