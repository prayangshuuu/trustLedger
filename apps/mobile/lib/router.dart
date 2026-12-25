import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'screens/account_screen.dart';
import 'screens/assistant_screen.dart';
import 'screens/bhorsha_chat_screen.dart';
import 'screens/connect_data_screen.dart';
import 'screens/consent_screen.dart';
import 'screens/dashboard_screen.dart';
import 'screens/loan_offer_screen.dart';
import 'screens/officer_screen.dart';
import 'screens/privacy_screen.dart';
import 'screens/processing_screen.dart';
import 'screens/reasons_screen.dart';
import 'screens/repayment_screen.dart';
import 'screens/review_screen.dart';
import 'screens/score_reveal_screen.dart';
import 'screens/settings_screen.dart';
import 'screens/welcome_screen.dart';
import 'state/app_state.dart';

/// Real URLs for every screen. Routes behind the session redirect to `/` when it is missing,
/// and routes that need a decision fall back to `/connect`.
abstract final class Routes {
  static const home = '/';
  static const consent = '/consent';
  static const connect = '/connect';
  static const review = '/review';
  static const processing = '/processing';
  static const score = '/score';
  static const reasons = '/reasons';
  static const loan = '/loan';
  static const repay = '/repay';
  static const bhorsha = '/bhorsha';
  static const settings = '/settings';
  static const login = '/login';
  static const register = '/register';
  static const dashboard = '/dashboard';
  static const assistant = '/assistant';
  static const officer = '/officer';
  static const privacy = '/privacy';
}

String? redirectFor(AppState state, String location) {
  const open = {Routes.home, Routes.login, Routes.register, Routes.officer, Routes.privacy};
  if (open.contains(location)) return null;
  if (!state.hasSession) return Routes.home;
  const needsDecision = {Routes.score, Routes.reasons, Routes.loan};
  if (needsDecision.contains(location) && state.decision == null) return Routes.connect;
  if (location == Routes.repay && state.applicationId == null) return Routes.connect;
  return null;
}

GoRouter buildRouter(AppState state, {String initialLocation = Routes.home}) {
  GoRoute page(String path, Widget Function() screen) => GoRoute(
    path: path,
    pageBuilder: (context, _) => MaterialPage(key: ValueKey(path), child: screen()),
  );
  return GoRouter(
    initialLocation: initialLocation,
    refreshListenable: state,
    redirect: (context, s) => redirectFor(state, s.matchedLocation),
    routes: [
      page(Routes.home, () => WelcomeScreen(state: state)),
      page(Routes.consent, () => ConsentScreen(state: state)),
      page(Routes.connect, () => ConnectDataScreen(state: state)),
      page(Routes.review, () => ReviewScreen(state: state)),
      page(Routes.processing, () => ProcessingScreen(state: state)),
      page(Routes.score, () => ScoreRevealScreen(state: state)),
      page(Routes.reasons, () => ReasonsScreen(state: state)),
      page(Routes.loan, () => LoanOfferScreen(state: state)),
      page(Routes.repay, () => RepaymentScreen(state: state)),
      page(Routes.bhorsha, () => BhorshaChatScreen(state: state)),
      page(Routes.settings, () => SettingsScreen(state: state)),
      page(Routes.login, () => AccountScreen(state: state)),
      page(Routes.register, () => AccountScreen(state: state, register: true)),
      page(Routes.dashboard, () => DashboardScreen(state: state)),
      page(Routes.assistant, () => AssistantScreen(state: state)),
      page(Routes.privacy, () => PrivacyScreen(state: state)),
      page(Routes.officer, () => OfficerScreen(state: state)),
    ],
  );
}
