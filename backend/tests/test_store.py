import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

import pytest

from app import store


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    monkeypatch.setattr(store, "_engine", None)
    store.init_db()
    yield path
    store._engine.dispose()


def test_owner_scope_and_restart(db):
    a, b = store.create_user(), store.create_user()
    assert store.user_exists(a) and not store.user_exists("invalid")
    doc = {"id": "same", "text": "दावा"}
    store.put(a, "session", doc)
    with pytest.raises(KeyError):
        store.get(b, "session", "same")
    with pytest.raises(KeyError):
        store.update(b, "session", "same", lambda d: d)
    with pytest.raises(KeyError):
        store.put("invalid", "session", doc)
    with pytest.raises(ValueError):
        store.put(a, "session", doc)
    other = store.put(b, "session", {"id": "same", "text": "other"})
    store.put(a, "claim", doc)
    store.init_db()
    assert store.list_docs(a, "session") == [doc]
    assert store.get(a, "claim", "same") == doc
    store.reset(a)
    assert store.user_exists(a)
    assert store.list_docs(a, "session") == store.list_docs(a, "claim") == []
    assert store.get(b, "session", "same") == other
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute("SELECT owner FROM audit_events").fetchall() == [(b,)]


def test_rollback_and_no_duplicate_events(db):
    owner = store.create_user()
    doc = store.put(owner, "claim", {"id": "1", "text": "private"})

    def invalid(d):
        d["text"] = "change"
        raise ValueError("failed validation")

    with pytest.raises(ValueError):
        store.update(owner, "claim", "1", invalid)
    with pytest.raises(ValueError):
        store.update(owner, "claim", "1", lambda d: {"id": "2"})
    assert store.update(owner, "claim", "1", lambda d: d) == doc
    with closing(sqlite3.connect(db)) as conn:
        events = conn.execute("SELECT * FROM audit_events").fetchall()
        assert len(events) == 1 and "private" not in repr(events)


def test_reject_newer_schema(db):
    with closing(sqlite3.connect(db)) as conn:
        conn.execute("PRAGMA user_version = 9999")
    with pytest.raises(RuntimeError, match="incompatible"):
        store.init_db()
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute("PRAGMA user_version").fetchone() == (9999,)


def test_concurrent_updates_are_serialized(db):
    owner = store.create_user()
    store.put(owner, "claim", {"id": "1", "count": 0})

    def increment(_):
        def mutate(d):
            d["count"] += 1
            return d

        return store.update(owner, "claim", "1", mutate)["count"]

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert sorted(pool.map(increment, range(12))) == list(range(1, 13))
    assert store.get(owner, "claim", "1")["count"] == 12


def test_memory_db_is_visible_to_worker_threads(db, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    store.init_db()
    owner = store.create_user()
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert all(pool.map(store.user_exists, [owner] * 4))


def test_simultaneous_claim_submissions_share_one_receipt(db):
    from app import insurance

    owner = store.create_user()
    claim = insurance.new_claim(
        "rider-accident",
        {
            "incident_date": "2025-01-01",
            "location": "Andheri",
            "description": "Bike slipped on a wet road.",
            "impact": "Reported a scraped knee.",
        },
    )
    store.put(owner, "claim", claim)

    def submit(_):
        return store.update(
            owner, "claim", claim["id"],
            lambda current: insurance.submit(current, claim["revision"], "same-key", True),
        )

    with ThreadPoolExecutor(max_workers=4) as pool:
        submissions = list(pool.map(submit, range(4)))
    assert all(item == submissions[0] for item in submissions)
    assert submissions[0]["status"] == "acknowledged"
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM audit_events").fetchone() == (2,)
