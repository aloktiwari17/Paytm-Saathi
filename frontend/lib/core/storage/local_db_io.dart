import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';
import 'package:saathi/core/storage/local_db.dart';

LocalDatabase createLocalDatabase() => SqfliteLocalDatabase();

class SqfliteLocalDatabase implements LocalDatabase {
  Database? _db;

  @override
  bool get isInMemoryWebStore => false;

  @override
  Future<void> init() async {
    if (_db != null) return;
    final dbPath = await getDatabasesPath();
    final path = p.join(dbPath, 'saathi_local.db');
    _db = await openDatabase(
      path,
      version: 1,
      onCreate: (db, version) async {
        await db.execute('''
          CREATE TABLE cached_cases (
            id TEXT PRIMARY KEY,
            module_type TEXT NOT NULL,
            title TEXT NOT NULL,
            summary TEXT NOT NULL,
            status TEXT NOT NULL,
            ticket_ref TEXT NOT NULL,
            amount_paise INTEGER,
            is_simulated INTEGER NOT NULL DEFAULT 1
          )
        ''');
      },
    );
  }

  @override
  Future<List<Map<String, dynamic>>> getCachedCases() async {
    await init();
    return _db!.query('cached_cases');
  }

  @override
  Future<void> upsertCachedCases(List<Map<String, dynamic>> cases) async {
    await init();
    final batch = _db!.batch();
    for (final item in cases) {
      batch.insert('cached_cases', {
        'id': item['id'],
        'module_type': item['module_type'],
        'title': item['title'],
        'summary': item['summary'] ?? '',
        'status': item['status'],
        'ticket_ref': item['ticket_ref'],
        'amount_paise': item['amount_paise'],
        'is_simulated':
            (item['is_simulated'] == true || item['is_simulated'] == 1) ? 1 : 0,
      }, conflictAlgorithm: ConflictAlgorithm.replace);
    }
    await batch.commit(noResult: true);
  }

  @override
  Future<void> clearAll() async {
    await init();
    await _db!.delete('cached_cases');
  }
}
