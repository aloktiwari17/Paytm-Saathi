CREATE TABLE loan_documents (
    owner TEXT NOT NULL REFERENCES demo_users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK(kind='loan'),
    id TEXT NOT NULL,
    body TEXT NOT NULL CHECK(json_valid(body) AND json_extract(body, '$.id') IS id),
    version INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (owner, kind, id)
);

CREATE TABLE speech_usage (
    day TEXT PRIMARY KEY,
    requests INTEGER NOT NULL CHECK(requests >= 0)
);
