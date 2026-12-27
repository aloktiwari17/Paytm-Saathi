CREATE TABLE emi_plans (
 owner TEXT PRIMARY KEY REFERENCES demo_users(id) ON DELETE CASCADE,
 revision INTEGER NOT NULL CHECK(revision > 0),
 body TEXT NOT NULL CHECK(json_valid(body))
);
