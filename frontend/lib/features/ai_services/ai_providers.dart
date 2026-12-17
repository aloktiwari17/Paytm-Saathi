import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:saathi/features/ai_services/ai_api_client.dart';
import 'package:saathi/features/ai_services/ai_repository.dart';
import 'package:saathi/features/ai_services/offline_emergency_service.dart';

/// Manual Riverpod providers (no codegen) for the Saathi AI data layer.
final aiApiClientProvider = Provider<AiApiClient>((ref) {
  return AiApiClient();
});

final offlineEmergencyServiceProvider = Provider<OfflineEmergencyService>((ref) {
  return OfflineEmergencyService();
});

final aiRepositoryProvider = Provider<AiRepository>((ref) {
  return AiRepository(
    client: ref.watch(aiApiClientProvider),
    offlineEmergency: ref.watch(offlineEmergencyServiceProvider),
  );
});
