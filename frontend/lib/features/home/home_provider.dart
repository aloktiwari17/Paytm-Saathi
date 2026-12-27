import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:saathi/core/network/api_client.dart';
import 'package:saathi/core/storage/local_db.dart';

class DemoCaseItem {
  const DemoCaseItem({
    required this.id,
    required this.moduleType,
    required this.title,
    required this.summary,
    required this.status,
    required this.ticketRef,
    this.amountPaise,
    this.isSimulated = true,
  });

  final String id;
  final String moduleType;
  final String title;
  final String summary;
  final String status;
  final String ticketRef;
  final int? amountPaise;
  final bool isSimulated;

  factory DemoCaseItem.fromJson(Map<String, dynamic> json) {
    return DemoCaseItem(
      id: json['id']?.toString() ?? '',
      moduleType: json['module_type']?.toString() ?? 'fraud',
      title: json['title']?.toString() ?? '',
      summary: json['summary']?.toString() ?? '',
      status: json['status']?.toString() ?? 'DRAFT',
      ticketRef: json['ticket_ref']?.toString() ?? '',
      amountPaise: json['amount_paise'] is int
          ? json['amount_paise'] as int
          : null,
      isSimulated: json['is_simulated'] == true || json['is_simulated'] == 1,
    );
  }

  Map<String, dynamic> toMap() => {
    'id': id,
    'module_type': moduleType,
    'title': title,
    'summary': summary,
    'status': status,
    'ticket_ref': ticketRef,
    'amount_paise': amountPaise,
    'is_simulated': isSimulated,
  };
}

class HomeDashboardState {
  const HomeDashboardState({
    required this.backendConnected,
    required this.aiProviderMode,
    required this.personaName,
    required this.location,
    required this.occupation,
    required this.weeklyEarningsPaise,
    required this.upcomingEmiPaise,
    required this.sampleDailyEarningsPaise,
    required this.sampleCases,
  });

  final bool backendConnected;
  final String aiProviderMode;
  final String personaName;
  final String location;
  final String occupation;
  final int? weeklyEarningsPaise;
  final int? upcomingEmiPaise;
  final int? sampleDailyEarningsPaise;
  final List<DemoCaseItem> sampleCases;

  static const HomeDashboardState offlineFallback = HomeDashboardState(
    backendConnected: false,
    aiProviderMode: 'offline',
    personaName: 'Ramesh Kumar',
    location: 'Mumbai',
    occupation: 'Delivery partner',
    weeklyEarningsPaise: 595000,
    upcomingEmiPaise: 270000,
    sampleDailyEarningsPaise: 85000,
    sampleCases: [
      DemoCaseItem(
        id: 'case-loan-001',
        moduleType: 'loan',
        title: 'Two-Wheeler Working Capital Loan Offer (Simulated)',
        summary: 'Fictional KFS review: INR 25,000 principal, INR 2,700 monthly EMI.',
        status: 'REVIEW_PENDING',
        ticketRef: 'SAATHI-LON-1001',
        amountPaise: 2500000,
      ),
      DemoCaseItem(
        id: 'case-ins-001',
        moduleType: 'insurance',
        title: 'Minor Road Slippage Accident Claim (Simulated)',
        summary: 'Synthetic delivery shift accident draft awaiting document checklist.',
        status: 'DRAFT',
        ticketRef: 'SAATHI-INS-2001',
        amountPaise: 420000,
      ),
      DemoCaseItem(
        id: 'case-frd-001',
        moduleType: 'fraud',
        title: 'Fake Delivery Bonus UPI Collect Alert (Simulated)',
        summary: 'Simulated report for deceptive QR/UPI collect request.',
        status: 'SUBMITTED_SIMULATED',
        ticketRef: 'SAATHI-FRD-3001',
        amountPaise: 150000,
      ),
    ],
  );
}

final homeDashboardProvider =
    AsyncNotifierProvider<HomeDashboardNotifier, HomeDashboardState>(
      HomeDashboardNotifier.new,
    );

class HomeDashboardNotifier extends AsyncNotifier<HomeDashboardState> {
  @override
  Future<HomeDashboardState> build() => _fetchOrFallback();

  Future<void> refresh() async {
    state = const AsyncValue.loading();
    state = AsyncValue.data(await _fetchOrFallback());
  }

  Future<void> resetDemo() async {
    final api = ref.read(apiClientProvider);
    final db = ref.read(localDatabaseProvider);
    try {
      final personaJson = await api.post('/demo/persona/reset');
      final cases = _parseCases(personaJson['sample_cases']);
      await db.upsertCachedCases(cases.map((e) => e.toMap()).toList());
      state = AsyncValue.data(_fromPersonaJson(personaJson, aiMode: 'mock'));
    } catch (_) {
      await db.clearAll();
      state = const AsyncValue.data(HomeDashboardState.offlineFallback);
    }
  }

  Future<HomeDashboardState> _fetchOrFallback() async {
    final api = ref.read(apiClientProvider);
    final db = ref.read(localDatabaseProvider);
    try {
      final health = await api.get('/health');
      final persona = await api.get('/demo/persona');
      final cases = _parseCases(persona['sample_cases']);
      await db.upsertCachedCases(cases.map((e) => e.toMap()).toList());
      return _fromPersonaJson(
        persona,
        aiMode: health['ai_provider_mode']?.toString() ?? 'mock',
      );
    } catch (_) {
      final cached = await db.getCachedCases();
      if (cached.isNotEmpty) {
        return HomeDashboardState(
          backendConnected: false,
          aiProviderMode: 'offline',
          personaName: HomeDashboardState.offlineFallback.personaName,
          location: HomeDashboardState.offlineFallback.location,
          occupation: HomeDashboardState.offlineFallback.occupation,
          weeklyEarningsPaise:
              HomeDashboardState.offlineFallback.weeklyEarningsPaise,
          upcomingEmiPaise: HomeDashboardState.offlineFallback.upcomingEmiPaise,
          sampleDailyEarningsPaise:
              HomeDashboardState.offlineFallback.sampleDailyEarningsPaise,
          sampleCases: cached.map(DemoCaseItem.fromJson).toList(),
        );
      }
      return HomeDashboardState.offlineFallback;
    }
  }

  List<DemoCaseItem> _parseCases(dynamic raw) {
    if (raw is! List) return [];
    return raw
        .whereType<Map<String, dynamic>>()
        .map(DemoCaseItem.fromJson)
        .toList();
  }

  HomeDashboardState _fromPersonaJson(
    Map<String, dynamic> persona, {
    required String aiMode,
  }) {
    return HomeDashboardState(
      backendConnected: true,
      aiProviderMode: aiMode,
      personaName: persona['name']?.toString() ?? 'Ramesh Kumar',
      location: persona['location']?.toString() ?? 'Mumbai',
      occupation: persona['occupation']?.toString() ?? 'Delivery partner',
      weeklyEarningsPaise:
          (persona['weekly_earnings_paise'] as num?)?.toInt(),
      upcomingEmiPaise:
          (persona['upcoming_emi_paise'] as num?)?.toInt(),
      sampleDailyEarningsPaise:
          (persona['avg_daily_earnings_paise'] as num?)?.toInt(),
      sampleCases: _parseCases(persona['sample_cases']),
    );
  }
}
