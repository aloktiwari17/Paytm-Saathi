import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'app_localizations_en.dart';
import 'app_localizations_hi.dart';
import 'app_localizations_mr.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of AppLocalizations
/// returned by `AppLocalizations.of(context)`.
///
/// Applications need to include `AppLocalizations.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'l10n/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: AppLocalizations.localizationsDelegates,
///   supportedLocales: AppLocalizations.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the AppLocalizations.supportedLocales
/// property.
abstract class AppLocalizations {
  AppLocalizations(String locale)
    : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static AppLocalizations of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations)!;
  }

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
        delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
      ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('en'),
    Locale('hi'),
    Locale('mr'),
  ];

  /// No description provided for @appTitle.
  ///
  /// In en, this message translates to:
  /// **'Saathi'**
  String get appTitle;

  /// No description provided for @appTagline.
  ///
  /// In en, this message translates to:
  /// **'Your trusted financial companion'**
  String get appTagline;

  /// No description provided for @navHome.
  ///
  /// In en, this message translates to:
  /// **'Home'**
  String get navHome;

  /// No description provided for @navCases.
  ///
  /// In en, this message translates to:
  /// **'My Cases'**
  String get navCases;

  /// No description provided for @navSpeak.
  ///
  /// In en, this message translates to:
  /// **'Speak'**
  String get navSpeak;

  /// No description provided for @navSuraksha.
  ///
  /// In en, this message translates to:
  /// **'Suraksha'**
  String get navSuraksha;

  /// No description provided for @navProfile.
  ///
  /// In en, this message translates to:
  /// **'Profile'**
  String get navProfile;

  /// No description provided for @onboardingWelcome.
  ///
  /// In en, this message translates to:
  /// **'Welcome to Saathi'**
  String get onboardingWelcome;

  /// No description provided for @onboardingSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Understand loans, prepare accident claims, and stay safe from payment scams in your language.'**
  String get onboardingSubtitle;

  /// No description provided for @selectLanguageTitle.
  ///
  /// In en, this message translates to:
  /// **'Choose your language'**
  String get selectLanguageTitle;

  /// No description provided for @safetyNoticeTitle.
  ///
  /// In en, this message translates to:
  /// **'Safe Simulation Mode'**
  String get safetyNoticeTitle;

  /// No description provided for @safetyNoticeBody.
  ///
  /// In en, this message translates to:
  /// **'Saathi never moves real money, never asks for your OTP or UPI PIN, and never files real police or bank complaints.'**
  String get safetyNoticeBody;

  /// No description provided for @getStarted.
  ///
  /// In en, this message translates to:
  /// **'Continue to Saathi'**
  String get getStarted;

  /// No description provided for @greetingPrefix.
  ///
  /// In en, this message translates to:
  /// **'Namaste,'**
  String get greetingPrefix;

  /// No description provided for @emergencyBannerTitle.
  ///
  /// In en, this message translates to:
  /// **'Emergency Fraud Help (1930)'**
  String get emergencyBannerTitle;

  /// No description provided for @emergencyBannerSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Instant offline steps if money was taken or a scam happened'**
  String get emergencyBannerSubtitle;

  /// No description provided for @emergencyAction.
  ///
  /// In en, this message translates to:
  /// **'Open SOS Guide'**
  String get emergencyAction;

  /// No description provided for @demoSnapshotTitle.
  ///
  /// In en, this message translates to:
  /// **'Ramesh\'s Weekly Snapshot (Simulated)'**
  String get demoSnapshotTitle;

  /// No description provided for @earningsLabel.
  ///
  /// In en, this message translates to:
  /// **'Weekly Earnings'**
  String get earningsLabel;

  /// No description provided for @upcomingEmiLabel.
  ///
  /// In en, this message translates to:
  /// **'Upcoming EMI'**
  String get upcomingEmiLabel;

  /// No description provided for @sampleDailyEarningsLabel.
  ///
  /// In en, this message translates to:
  /// **'Demo daily average'**
  String get sampleDailyEarningsLabel;

  /// No description provided for @modulesHeading.
  ///
  /// In en, this message translates to:
  /// **'How can Saathi help today?'**
  String get modulesHeading;

  /// No description provided for @loanModuleTitle.
  ///
  /// In en, this message translates to:
  /// **'Understand Loan'**
  String get loanModuleTitle;

  /// No description provided for @loanModuleDesc.
  ///
  /// In en, this message translates to:
  /// **'Check real costs, EMI shortfall & key terms'**
  String get loanModuleDesc;

  /// No description provided for @insuranceModuleTitle.
  ///
  /// In en, this message translates to:
  /// **'Accident Claim'**
  String get insuranceModuleTitle;

  /// No description provided for @insuranceModuleDesc.
  ///
  /// In en, this message translates to:
  /// **'Speak what happened & prepare claim checklist'**
  String get insuranceModuleDesc;

  /// No description provided for @surakshaModuleTitle.
  ///
  /// In en, this message translates to:
  /// **'Saathi Suraksha'**
  String get surakshaModuleTitle;

  /// No description provided for @surakshaModuleDesc.
  ///
  /// In en, this message translates to:
  /// **'Check suspicious messages & report fraud'**
  String get surakshaModuleDesc;

  /// No description provided for @speakPromptTitle.
  ///
  /// In en, this message translates to:
  /// **'Speak or Type with Saathi'**
  String get speakPromptTitle;

  /// No description provided for @speakPromptHint.
  ///
  /// In en, this message translates to:
  /// **'Ask about a loan, an accident, or a suspicious message...'**
  String get speakPromptHint;

  /// No description provided for @typedInputFallback.
  ///
  /// In en, this message translates to:
  /// **'Prefer typing? Enter your question below'**
  String get typedInputFallback;

  /// No description provided for @backendOnline.
  ///
  /// In en, this message translates to:
  /// **'Backend Connected (Mock AI Mode)'**
  String get backendOnline;

  /// No description provided for @backendOffline.
  ///
  /// In en, this message translates to:
  /// **'Offline Shell Mode (Local Cache Active)'**
  String get backendOffline;

  /// No description provided for @placeholderBadge.
  ///
  /// In en, this message translates to:
  /// **'Phase 1 Shell'**
  String get placeholderBadge;

  /// No description provided for @resetDemoButton.
  ///
  /// In en, this message translates to:
  /// **'Reset Demo Data'**
  String get resetDemoButton;

  /// No description provided for @languageSetting.
  ///
  /// In en, this message translates to:
  /// **'App Language'**
  String get languageSetting;

  /// No description provided for @simulationLabel.
  ///
  /// In en, this message translates to:
  /// **'Simulation'**
  String get simulationLabel;

  /// No description provided for @fraudHelpLabel.
  ///
  /// In en, this message translates to:
  /// **'Fraud Help · 1930'**
  String get fraudHelpLabel;

  /// No description provided for @supportingGreeting.
  ///
  /// In en, this message translates to:
  /// **'Ask anything about loans, claims, or scams'**
  String get supportingGreeting;

  /// No description provided for @speakOrType.
  ///
  /// In en, this message translates to:
  /// **'Speak or type'**
  String get speakOrType;

  /// No description provided for @loanTileTitle.
  ///
  /// In en, this message translates to:
  /// **'Understand\nLoan'**
  String get loanTileTitle;

  /// No description provided for @claimTileTitle.
  ///
  /// In en, this message translates to:
  /// **'Accident\nClaim'**
  String get claimTileTitle;

  /// No description provided for @scamTileTitle.
  ///
  /// In en, this message translates to:
  /// **'Check a\nScam'**
  String get scamTileTitle;

  /// No description provided for @weeklyEarningsShort.
  ///
  /// In en, this message translates to:
  /// **'Weekly earnings'**
  String get weeklyEarningsShort;

  /// No description provided for @nextEmiShort.
  ///
  /// In en, this message translates to:
  /// **'Next EMI'**
  String get nextEmiShort;

  /// No description provided for @availableCashShort.
  ///
  /// In en, this message translates to:
  /// **'Available cash'**
  String get availableCashShort;

  /// No description provided for @simulatedDataTag.
  ///
  /// In en, this message translates to:
  /// **'Simulated data'**
  String get simulatedDataTag;

  /// No description provided for @voiceStateIdle.
  ///
  /// In en, this message translates to:
  /// **'Tap mic to speak or type'**
  String get voiceStateIdle;

  /// No description provided for @voiceStateListening.
  ///
  /// In en, this message translates to:
  /// **'Listening...'**
  String get voiceStateListening;

  /// No description provided for @voiceStateProcessing.
  ///
  /// In en, this message translates to:
  /// **'Understanding...'**
  String get voiceStateProcessing;
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(lookupAppLocalizations(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['en', 'hi', 'mr'].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'en':
      return AppLocalizationsEn();
    case 'hi':
      return AppLocalizationsHi();
    case 'mr':
      return AppLocalizationsMr();
  }

  throw FlutterError(
    'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
    'an issue with the localizations generation tool. Please file an issue '
    'on GitHub with a reproducible sample app and the gen-l10n configuration '
    'that was used.',
  );
}
