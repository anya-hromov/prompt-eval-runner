'''SQLite storage for evaluation runs.'''

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import sqlite3

SCHEMA = '''
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    scorer TEXT NOT NULL,
    total INTEGER NOT NULL,
    passed INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    case_name TEXT NOT NULL,
    expected TEXT NOT NULL,
    actual TEXT NOT NULL,
    passed INTEGER NOT NULL
);
'''


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    conn.executescript(SCHEMA)
    return conn


def record_run(path: Path, scorer: str, rows: list[tuple[str, str, str, bool]]) -> int:
    conn = connect(path)
    try:
        created = datetime.now(timezone.utc).isoformat(timespec='seconds')
        total = len(rows)
        passed = sum(1 for row in rows if row[3])
        cur = conn.execute(
            'INSERT INTO runs(created_at, scorer, total, passed) VALUES (?, ?, ?, ?)',
            (created, scorer, total, passed),
        )
        run_id = int(cur.lastrowid)
        conn.executemany(
            'INSERT INTO results(run_id, case_name, expected, actual, passed) VALUES (?, ?, ?, ?, ?)',
            [(run_id, name, expected, actual, int(ok)) for name, expected, actual, ok in rows],
        )
        conn.commit()
        return run_id
    finally:
        conn.close()


def latest_run(path: Path) -> dict | None:
    conn = connect(path)
    try:
        row = conn.execute(
            'SELECT id, created_at, scorer, total, passed FROM runs ORDER BY id DESC LIMIT 1'
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()
