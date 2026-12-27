CREATE TABLE tickets (
 owner TEXT NOT NULL REFERENCES demo_users(id) ON DELETE CASCADE,
 id TEXT NOT NULL,
 body TEXT NOT NULL CHECK(json_valid(body)),
 PRIMARY KEY(owner,id)
);
