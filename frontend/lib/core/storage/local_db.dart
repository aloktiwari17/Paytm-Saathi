import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'local_db_io.dart' if (dart.library.html) 'local_db_web.dart' as impl;

/// Platform-independent local database interface for offline cases & drafts.
///
/// - Android / iOS / macOS: backed by `sqflite` SQLite persistence.
/// - Web / Chrome: backed by a clearly labeled in-memory development store
///   (session-scoped; resets on browser reload).
abstract class LocalDatabase {
  Future<void> init();
  Future<List<Map<String, dynamic>>> getCachedCases();
  Future<void> upsertCachedCases(List<Map<String, dynamic>> cases);
  Future<void> clearAll();
  bool get isInMemoryWebStore;
}

final localDatabaseProvider = Provider<LocalDatabase>((ref) {
  return impl.createLocalDatabase();
});
