import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';
import 'package:saathi/app/scaffold_with_nav.dart';
import 'package:saathi/features/cases/cases_shell_screen.dart';
import 'package:saathi/features/fraud/suraksha_shell_screen.dart';
import 'package:saathi/features/home/home_screen.dart';
import 'package:saathi/features/onboarding/onboarding_screen.dart';
import 'package:saathi/features/onboarding/splash_screen.dart';
import 'package:saathi/features/profile/profile_shell_screen.dart';
import 'package:saathi/shared/widgets/placeholder_feature_screen.dart';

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
      StatefulShellRoute.indexedStack(
        builder: (context, state, navigationShell) {
          return ScaffoldWithNavBar(navigationShell: navigationShell);
        },
        branches: [
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/home',
                builder: (context, state) => const HomeScreen(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/cases',
                builder: (context, state) => const CasesShellScreen(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/suraksha',
                builder: (context, state) => const SurakshaShellScreen(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/profile',
                builder: (context, state) => const ProfileShellScreen(),
              ),
            ],
          ),
        ],
      ),
      // Placeholder routes for Phase 2-4 features
      GoRoute(
        path: '/loan',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => const PlaceholderFeatureScreen(
          title: 'Loan Assistant',
          ownerLabel: 'Developer 1',
          plannedPhase: 'Phase 4',
          icon: LucideIcons.landmark,
          description: 'Key Facts Statement (KFS) explainer, income fluctuation & EMI shortfall simulator, and teach-back comprehension check.',
        ),
      ),
      GoRoute(
        path: '/insurance',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => const PlaceholderFeatureScreen(
          title: 'Accident Claim Assistant',
          ownerLabel: 'Developer 2',
          plannedPhase: 'Phase 4',
          icon: LucideIcons.heartPulse,
          description: 'Spoken accident intake, missing-field detection, editable claim form, document checklist, and simulated claim tracking.',
        ),
      ),
      GoRoute(
        path: '/suraksha/checker',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => const PlaceholderFeatureScreen(
          title: 'Scam Checker',
          ownerLabel: 'Developer 3 (Alok)',
          plannedPhase: 'Phase 3',
          icon: LucideIcons.scanSearch,
          description: 'Hybrid rule-based + AI scam analysis for pasted SMS/WhatsApp text, voice descriptions, and screenshots.',
        ),
      ),
      GoRoute(
        path: '/suraksha/complaint',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => const PlaceholderFeatureScreen(
          title: 'Fraud Complaint',
          ownerLabel: 'Developer 3 (Alok)',
          plannedPhase: 'Phase 3',
          icon: LucideIcons.fileWarning,
          description: 'Natural-language incident reconstruction, editable complaint draft, simulated submission, and deadline escalation.',
        ),
      ),
      GoRoute(
        path: '/emergency',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => const PlaceholderFeatureScreen(
          title: 'Emergency Assistance (1930)',
          ownerLabel: 'Developer 3 (Alok)',
          plannedPhase: 'Phase 2',
          icon: LucideIcons.phoneCall,
          description: 'Offline-first 1930 helpline, cybercrime.gov.in steps, and verified bank freeze checklist (zero backend/AI required).',
        ),
      ),
      GoRoute(
        path: '/cases/:id',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => PlaceholderFeatureScreen(
          title: 'Case Details (${state.pathParameters['id'] ?? ''})',
          ownerLabel: 'Developer 3 (Alok)',
          plannedPhase: 'Phase 2',
          icon: LucideIcons.folderKanban,
          description: 'Detailed case timeline, simulated submission status, and audit events.',
        ),
      ),
      GoRoute(
        path: '/settings',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => const PlaceholderFeatureScreen(
          title: 'Settings',
          ownerLabel: 'Developer 3 (Alok)',
          plannedPhase: 'Phase 2',
          icon: LucideIcons.settings,
          description: 'Notification preferences, offline cache management, and simulation disclosures.',
        ),
      ),
    ],
  );
});
