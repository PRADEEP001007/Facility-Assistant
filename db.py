"""PostgreSQL access layer: every incident operation hits the real database."""
from datetime import datetime, timezone

import psycopg
import streamlit as st
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from config import get_setting

STATUSES = ["Open", "In Progress", "On Hold", "Resolved", "Closed"]
PRIORITIES = ["Critical", "High", "Medium", "Low"]
UPDATABLE = {"status", "priority", "assigned_team"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS incidents (
    id                    SERIAL PRIMARY KEY,
    incident_id           TEXT UNIQUE NOT NULL,
    issue_type            TEXT NOT NULL,
    location              TEXT NOT NULL,
    description           TEXT NOT NULL,
    priority              TEXT NOT NULL,
    assigned_team         TEXT NOT NULL,
    status                TEXT NOT NULL DEFAULT 'Open',
    reported_by           TEXT,
    classification_reason TEXT,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    history               JSONB NOT NULL DEFAULT '[]'::jsonb
);
CREATE INDEX IF NOT EXISTS idx_incidents_created ON incidents (created_at DESC);
"""


@st.cache_resource
def _database_url() -> str:
    """Reads the connection string once and makes sure the table exists."""
    url = get_setting("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set. Add it to .env or Streamlit secrets.")
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute(SCHEMA)
    return url


def _connect():
    # A short-lived connection per operation survives serverless databases
    # (like Neon) pausing when idle.
    return psycopg.connect(_database_url(), row_factory=dict_row, autocommit=True)


def _now():
    return datetime.now(timezone.utc)


def _clean(row):
    if row:
        row.pop("id", None)
    return row


def insert_incident(data: dict) -> dict:
    now = _now()
    history = [{"at": now.isoformat(), "change": "Incident created", "by": "assistant"}]
    with _connect() as conn:
        seq = conn.execute(
            "SELECT nextval(pg_get_serial_sequence('incidents', 'id')) AS n"
        ).fetchone()["n"]
        row = conn.execute(
            """INSERT INTO incidents (id, incident_id, issue_type, location, description,
                   priority, assigned_team, reported_by, classification_reason,
                   created_at, updated_at, history)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
               RETURNING *""",
            (seq, f"INC-{seq:04d}", data["issue_type"], data["location"], data["description"],
             data["priority"], data["assigned_team"], data.get("reported_by"),
             data.get("classification_reason"), now, now, Jsonb(history)),
        ).fetchone()
    return _clean(row)


def find_incident(incident_id: str):
    with _connect() as conn:
        row = conn.execute("SELECT * FROM incidents WHERE incident_id = %s",
                           (incident_id.strip().upper(),)).fetchone()
    return _clean(row)


def _as_list(v):
    return v if isinstance(v, list) else [v]


def find_incidents(status=None, priority=None, team=None, search=None, limit=50):
    where, params = [], []
    if status:
        where.append("status = ANY(%s)"); params.append(_as_list(status))
    if priority:
        where.append("priority = ANY(%s)"); params.append(_as_list(priority))
    if team:
        where.append("assigned_team = ANY(%s)"); params.append(_as_list(team))
    if search:
        term = "%" + search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        where.append("(incident_id ILIKE %s OR location ILIKE %s OR description ILIKE %s "
                     "OR issue_type ILIKE %s OR COALESCE(reported_by, '') ILIKE %s)")
        params.extend([term] * 5)

    sql = "SELECT * FROM incidents"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY created_at DESC"
    if limit:
        sql += " LIMIT %s"; params.append(int(limit))

    with _connect() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [_clean(r) for r in rows]


def modify_incident(incident_id: str, changes: dict, note: str | None = None, by="assistant"):
    changes = {k: v for k, v in changes.items() if k in UPDATABLE and v not in (None, "")}
    if not changes and not note:
        return None
    summary = ", ".join(f"{k} -> {v}" for k, v in changes.items()) or "note added"
    entry = {"at": _now().isoformat(), "change": summary, "by": by}
    if note:
        entry["note"] = note

    sets = [f"{col} = %s" for col in changes]  # column names come from the UPDATABLE whitelist
    sets += ["updated_at = now()", "history = history || %s"]
    params = list(changes.values()) + [Jsonb([entry]), incident_id.strip().upper()]
    with _connect() as conn:
        row = conn.execute(
            f"UPDATE incidents SET {', '.join(sets)} WHERE incident_id = %s RETURNING *", params
        ).fetchone()
    return _clean(row)