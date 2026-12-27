import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:saathi/shared/journey.dart';
import 'package:saathi/features/loan/loan_journey.dart';
import 'package:saathi/features/cases/saved_cases.dart';
import 'package:saathi/features/insurance/claim_screen.dart';

import 'dashboard_shell.dart';
import '../core/storage/local_prefs.dart';
import '../features/profile/rider_context.dart';

import 'package:saathi/features/cases/cases_shell_screen.dart';
import 'package:saathi/features/fraud/suraksha_shell_screen.dart';
import 'package:saathi/features/home/dashboard.dart';
import 'package:saathi/features/onboarding/onboarding_screen.dart';
import 'package:saathi/features/onboarding/splash_screen.dart';
import 'package:saathi/features/profile/profile_shell_screen.dart';
import 'package:saathi/features/profile/settings_screen.dart';

final _rootNavigatorKey = GlobalKey<NavigatorState>();

final routerProvider = Provider<GoRouter>((ref) {
  return GoRouter(
    navigatorKey: _rootNavigatorKey,
    initialLocation: '/splash',
    routes: [
      GoRoute(
        path: '/splash',
        builder: (context, state) => const SplashScreen(),
      ),
      GoRoute(
        path: '/onboarding',
        builder: (context, state) => const OnboardingScreen(),
      ),
      ShellRoute(
        builder: (_, state, child) =>
            DashboardShell(path: state.uri.path, child: child),
        routes: [
          GoRoute(path: '/home', builder: (_, state) => const Dashboard()),
          GoRoute(
            path: '/cases',
            builder: (_, state) => const CasesShellScreen(),
          ),
          GoRoute(
            path: '/suraksha',
            builder: (_, state) => const SurakshaShellScreen(),
          ),
          GoRoute(
            path: '/profile',
            builder: (_, state) => const ProfileShellScreen(),
          ),
          GoRoute(
            path: '/profile/income',
            builder: (_, state) => Consumer(
              builder: (context, ref, _) =>
                  RiderContext(ref.watch(languageProvider).code),
            ),
          ),
          GoRoute(path: '/history', builder: (_, state) => const SavedCases()),
          GoRoute(path: '/loan', builder: (_, state) => const LoanJourney()),
          GoRoute(
            path: '/loan/:id',
            builder: (_, state) =>
                LoanJourney(sessionId: state.pathParameters['id']),
          ),
          GoRoute(
            path: '/tickets/:id',
            builder: (_, state) =>
                Journey('tickets', caseId: state.pathParameters['id']),
          ),
          GoRoute(
            path: '/insurance/sessions/:id',
            builder: (_, state) =>
                Journey('insurance', caseId: state.pathParameters['id']),
          ),
          GoRoute(
            path: '/insurance/claims/:id',
            builder: (_, state) => ClaimScreen(state.pathParameters['id']!),
          ),
          for (final route in const {
            '/insurance': 'insurance',
            '/suraksha/checker': 'checker',
            '/suraksha/complaint': 'complaint',
            '/tickets': 'tickets',
            '/speak': 'speak',
          }.entries)
            GoRoute(
              path: route.key,

              builder: (context, state) => Journey(route.value),
            ),
          GoRoute(
            path: '/emergency',

            builder: (context, state) => const Emergency(),
          ),
          GoRoute(
            path: '/cases/:id',

            builder: (context, state) => const CasesShellScreen(),
          ),
          GoRoute(
            path: '/settings',

            builder: (context, state) => const SettingsScreen(),
          ),
        ],
      ),
    ],
  );
});
