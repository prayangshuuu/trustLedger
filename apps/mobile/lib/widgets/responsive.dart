import 'package:flutter/material.dart';

import '../design/theme.dart';

enum Breakpoint { compact, medium, expanded }

Breakpoint breakpointOf(BuildContext context) {
  final width = MediaQuery.sizeOf(context).width;
  if (width < TLayout.compactMax) return Breakpoint.compact;
  if (width <= TLayout.expandedMin) return Breakpoint.medium;
  return Breakpoint.expanded;
}

/// Keeps page content at a readable width. On a phone it fills the screen; in a desktop window or
/// browser the red cover still spans the whole width and the pages sit centred under it.
class PageColumn extends StatelessWidget {
  const PageColumn({super.key, required this.child, this.maxWidth = TLayout.contentMaxWidth, this.fill = true});

  final Widget child;
  final double maxWidth;

  /// False for a bar at the bottom of the page, which must not take the full height.
  final bool fill;

  @override
  Widget build(BuildContext context) => Align(
    alignment: Alignment.topCenter,
    heightFactor: fill ? null : 1,
    child: ConstrainedBox(
      constraints: BoxConstraints(maxWidth: maxWidth),
      child: child,
    ),
  );
}
