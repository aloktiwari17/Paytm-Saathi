CREATE TABLE demo_users (
    id TEXT PRIMARY KEY NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE documents (
    owner TEXT NOT NULL REFERENCES demo_users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK(kind IN ('claim', 'session')),
    id TEXT NOT NULL,
    body TEXT NOT NULL CHECK(json_valid(body) AND json_extract(body, '$.id') IS id),
    version INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (owner, kind, id)
);

CREATE TABLE audit_events (
    sequence INTEGER PRIMARY KEY,
    owner TEXT NOT NULL REFERENCES demo_users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    document_id TEXT NOT NULL,
    action TEXT NOT NULL,
    version INTEGER NOT NULL,
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(owner, kind, document_id, version)
);
