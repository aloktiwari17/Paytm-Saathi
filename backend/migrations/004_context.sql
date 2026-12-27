CREATE TABLE owner_profiles (
 owner TEXT PRIMARY KEY REFERENCES demo_users(id) ON DELETE CASCADE,
 body TEXT NOT NULL CHECK(json_valid(body)),
 revision INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE cash_days (
 owner TEXT NOT NULL REFERENCES demo_users(id) ON DELETE CASCADE,
 day TEXT NOT NULL,
 income INTEGER NOT NULL CHECK(income>=0),
 expenses INTEGER NOT NULL CHECK(expenses>=0),
 PRIMARY KEY(owner,day)
);
CREATE TABLE decisions (
 seq INTEGER PRIMARY KEY, owner TEXT NOT NULL REFERENCES demo_users(id) ON DELETE CASCADE,
 kind TEXT NOT NULL, document_id TEXT NOT NULL, revision INTEGER NOT NULL,
 detail TEXT NOT NULL CHECK(json_valid(detail)), recorded_at TEXT DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(owner,kind,document_id,revision)
);
