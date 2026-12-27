"""Single-tenant demo storage. Every document access requires an authenticated owner."""

import json
import os
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import contextmanager, nullcontext
from pathlib import Path
from threading import Lock
from uuid import uuid4

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Connection, Engine, make_url
from sqlalchemy.pool import StaticPool

_ROOT = Path(__file__).resolve().parents[1]
_engine: Engine | None = None
_memory_lock = Lock()


def _migrate(conn: Connection) -> None:
    # executescript() can commit before the script runs. Execute each statement
    # in our existing write transaction so the version advances atomically.
    version = conn.exec_driver_sql("PRAGMA user_version").scalar_one()
    scripts = sorted((_ROOT / "migrations").glob("[0-9]*_*.sql"))
    if not scripts or version > len(scripts):
        raise RuntimeError("Missing or incompatible storage migrations")
    for number, path in enumerate(scripts, start=1):
        if int(path.name.split("_")[0]) != number:
            raise RuntimeError("Storage migrations must be consecutive")
        if number <= version:
            continue
        sql = ""
        for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
            sql += line
            if sqlite3.complete_statement(sql):
                conn.exec_driver_sql(sql)
                sql = ""
        if sql.strip():
            raise RuntimeError(f"Incomplete SQL in {path.name}")
        conn.exec_driver_sql(f"PRAGMA user_version = {number}")


def init_db() -> None:
    """Initialize at application startup, before serving requests."""
    global _engine
    url = make_url(os.getenv("DATABASE_URL") or f"sqlite:///{_ROOT / 'saathi.db'}")
    if url.get_backend_name() != "sqlite":
        raise ValueError("Demo storage requires a SQLite URL")
    memory = url.database in (None, "", ":memory:")
    engine = create_engine(
        url,
        connect_args={"check_same_thread": False, "timeout": 10},
        **({"poolclass": StaticPool} if memory else {}),
    )

    @event.listens_for(engine, "connect")
    def configure(dbapi_connection, _record):
        dbapi_connection.execute("PRAGMA foreign_keys = ON")

    try:
        with engine.begin() as conn:
            conn.exec_driver_sql("BEGIN IMMEDIATE")
            _migrate(conn)
    except Exception:
        engine.dispose()
        raise
    if _engine is not None:
        _engine.dispose()
    _engine = engine


@contextmanager
def _transaction(*, write: bool = False) -> Iterator[Connection]:
    engine = _engine
    if engine is None:
        raise RuntimeError("Call init_db() before using storage")
    # An in-memory SQLite database shares a single connection across threads.
    with _memory_lock if isinstance(engine.pool, StaticPool) else nullcontext():
        with engine.begin() as conn:
            if write:
                conn.exec_driver_sql("BEGIN IMMEDIATE")
            yield conn


def create_user() -> str:
    owner = uuid4().hex
    with _transaction(write=True) as conn:
        conn.exec_driver_sql("INSERT INTO demo_users (id) VALUES (?)", (owner,))
    return owner


def user_exists(owner: str) -> bool:
    with _transaction() as conn:
        return conn.exec_driver_sql(
            "SELECT 1 FROM demo_users WHERE id = ?", (owner,)
        ).scalar() == 1


def _table(kind: str) -> str:
    # Only constants may be interpolated as SQL identifiers.
    return "loan_documents" if kind == "loan" else "documents"


def _read(conn: Connection, owner: str, kind: str, id: str) -> tuple[dict, int]:
    row = conn.exec_driver_sql(
        f"SELECT body, version FROM {_table(kind)} WHERE owner=? AND kind=? AND id=?",
        (owner, kind, id),
    ).first()
    if row is None:
        raise KeyError("Document not found")
    return json.loads(row.body), row.version


def get(owner: str, kind: str, id: str) -> dict:
    with _transaction() as conn:
        return _read(conn, owner, kind, id)[0]


def list_docs(owner: str, kind: str) -> list[dict]:
    with _transaction() as conn:
        rows = conn.exec_driver_sql(
            f"SELECT body FROM {_table(kind)} WHERE owner=? AND kind=? "
            "ORDER BY updated_at DESC, rowid DESC",
            (owner, kind),
        )
        return [json.loads(row.body) for row in rows]


def _audit(conn, owner, kind, id, action, version):
    from .decisions import record
    saved=_read(conn,owner,kind,id)[0]
    if "revision" in saved:
        record(conn,owner,kind,saved)
    # Exclude user narratives, transcripts, extracted fields and credentials.
    conn.exec_driver_sql(
        "INSERT INTO audit_events (owner,kind,document_id,action,version) "
        "VALUES (?,?,?,?,?)",
        (owner, kind, id, action, version),
    )


def put(owner: str, kind: str, doc: dict) -> dict:
    id = doc.get("id")
    if kind not in ("session", "claim", "loan") or not isinstance(id, str) or not id:
        raise ValueError("Invalid document kind or id")
    with _transaction(write=True) as conn:
        if not conn.exec_driver_sql("SELECT 1 FROM demo_users WHERE id=?", (owner,)).scalar():
            raise KeyError("User not found")
        result = conn.exec_driver_sql(
            f"INSERT INTO {_table(kind)} (owner,kind,id,body) VALUES (?,?,?,?) "
            "ON CONFLICT(owner,kind,id) DO NOTHING",
            (owner, kind, id, json.dumps(doc, ensure_ascii=False, allow_nan=False)),
        )
        if not result.rowcount:
            raise ValueError("Document already exists")
        _audit(conn, owner, kind, id, "created", 1)
    return doc


def claim_from_session(owner, doc, expected, reuse):
    """Check the source and insert its snapshot under the same SQLite write lock."""
    from .insurance import Conflict

    sid = doc["session_id"]
    with _transaction(write=True) as conn:
        session, _ = _read(conn, owner, "session", sid)
        if session["revision"] != expected:
            raise Conflict("The conversation changed. Refresh before creating a draft.")
        if reuse:
            match = conn.exec_driver_sql(
                "SELECT body FROM documents WHERE owner=? AND kind='claim' "
                "AND json_extract(body,'$.session_id')=? AND json_extract(body,'$.policy_id')=? "
                "AND json_extract(body,'$.source_revision')=? LIMIT 1",
                (owner, sid, doc["policy_id"], expected)).scalar()
            if match:
                return json.loads(match)
        doc["source_revision"] = expected
        conn.exec_driver_sql("INSERT INTO documents(owner,kind,id,body) VALUES (?,'claim',?,?)",
                             (owner, doc["id"], json.dumps(doc, ensure_ascii=False, allow_nan=False)))
        _audit(conn, owner, "claim", doc["id"], "created", 1)
    return doc


def update(owner: str, kind: str, id: str, fn: Callable[..., dict], *, with_connection=False) -> dict:
    """Run a short synchronous transformation under a write lock. No network I/O."""
    with _transaction(write=True) as conn:
        doc, version = _read(conn, owner, kind, id)
        original = json.dumps(doc, ensure_ascii=False, sort_keys=True)
        updated = fn(doc, conn) if with_connection else fn(doc)
        if not isinstance(updated, dict) or updated.get("id") != id:
            raise ValueError("Document identity cannot change")
        body = json.dumps(updated, ensure_ascii=False, allow_nan=False, sort_keys=True)
        if body != original:
            conn.exec_driver_sql(
                f"UPDATE {_table(kind)} SET body=?, version=version+1, updated_at=CURRENT_TIMESTAMP "
                "WHERE owner=? AND kind=? AND id=?",
                (body, owner, kind, id),
            )
            _audit(conn, owner, kind, id, "updated", version + 1)
    return updated


def reset(owner: str) -> None:
    """Clear only this demo user's data. Keep the authenticated identity usable."""
    with _transaction(write=True) as conn:
        for name in ("push_devices","emi_plans","loan_balance_snapshots","decisions","cash_days","owner_profiles"):
            conn.exec_driver_sql(f"DELETE FROM {name} WHERE owner=?", (owner,))
        conn.exec_driver_sql("DELETE FROM documents WHERE owner=?", (owner,))
        conn.exec_driver_sql("DELETE FROM loan_documents WHERE owner=?", (owner,))
        conn.exec_driver_sql("DELETE FROM tickets WHERE owner=?", (owner,))
        conn.exec_driver_sql("DELETE FROM audit_events WHERE owner=?", (owner,))
