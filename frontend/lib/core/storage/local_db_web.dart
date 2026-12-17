import 'package:saathi/core/storage/local_db.dart';

LocalDatabase createLocalDatabase() => InMemoryWebLocalDatabase();

/// Clearly labeled in-memory development database for Chrome / Web testing.
class InMemoryWebLocalDatabase implements LocalDatabase {
  final Map<String, Map<String, dynamic>> _cases = {};

  @override
  bool get isInMemoryWebStore => true;

  @override
  Future<void> init() async {}

  @override
  Future<List<Map<String, dynamic>>> getCachedCases() async {
    return _cases.values.map((e) => Map<String, dynamic>.from(e)).toList();
  }

  @override
  Future<void> upsertCachedCases(List<Map<String, dynamic>> cases) async {
    for (final item in cases) {
      final id = item['id']?.toString();
      if (id != null) {
        _cases[id] = Map<String, dynamic>.from(item);
      }
    }
  }

  @override
  Future<void> clearAll() async {
    _cases.clear();
  }
}
