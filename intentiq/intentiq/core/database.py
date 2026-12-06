"""SQLite storage. One local database; every project is a set of rows keyed by project_id.

All writes commit immediately, which is what gives projects their automatic saving.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from intentiq.config import data_dir

SCHEMA_VERSION = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS app_settings (key TEXT PRIMARY KEY, value TEXT);

CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    seed_keyword TEXT NOT NULL DEFAULT '',
    country TEXT NOT NULL DEFAULT 'International',
    language TEXT NOT NULL DEFAULT 'English',
    website_type TEXT NOT NULL DEFAULT 'Niche website',
    min_volume INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- One row per imported sheet (CSV files count as a single sheet with sheet = '').
CREATE TABLE IF NOT EXISTS import_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    path TEXT NOT NULL,
    sheet TEXT NOT NULL DEFAULT '',
    source_tool TEXT NOT NULL DEFAULT '',
    encoding TEXT NOT NULL DEFAULT '',
    delimiter TEXT NOT NULL DEFAULT '',
    columns_json TEXT NOT NULL DEFAULT '[]',
    mapping_json TEXT NOT NULL DEFAULT '{}',
    raw_rows INTEGER NOT NULL DEFAULT 0,
    valid_rows INTEGER NOT NULL DEFAULT 0,
    invalid_rows INTEGER NOT NULL DEFAULT 0,
    blank_rows INTEGER NOT NULL DEFAULT 0,
    imported_at TEXT NOT NULL
);

-- Raw-data layer: every non-blank source row, exactly as read (header -> text).
CREATE TABLE IF NOT EXISTS raw_rows (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id INTEGER NOT NULL REFERENCES import_files(id) ON DELETE CASCADE,
    row_num INTEGER NOT NULL,
    data_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_raw_file_row ON raw_rows(file_id, row_num);

-- Parsed keyword layer. Every raw row maps to exactly one keywords row, valid or invalid,
-- so nothing can silently disappear. Later phases add normalization/cluster tables.
CREATE TABLE IF NOT EXISTS keywords (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    file_id INTEGER NOT NULL REFERENCES import_files(id) ON DELETE CASCADE,
    raw_row_id INTEGER REFERENCES raw_rows(id) ON DELETE CASCADE,
    original TEXT NOT NULL DEFAULT '',
    volume REAL,
    difficulty REAL,
    cpc REAL,
    intent TEXT,
    parent_topic TEXT,
    traffic_potential REAL,
    country TEXT,
    serp_features TEXT,
    ranking_url TEXT,
    status TEXT NOT NULL DEFAULT 'imported',   -- 'imported' | 'invalid'
    note TEXT
);
CREATE INDEX IF NOT EXISTS idx_kw_project ON keywords(project_id, status);
CREATE INDEX IF NOT EXISTS idx_kw_file ON keywords(file_id);
"""


class Database:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else data_dir() / "intentiq.db"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.path, timeout=30)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys=ON")
        con.execute("PRAGMA journal_mode=WAL")
        return con

    @contextmanager
    def session(self):
        con = self.connect()
        try:
            yield con
            con.commit()
        except BaseException:
            con.rollback()
            raise
        finally:
            con.close()

    def _init(self) -> None:
        with self.session() as con:
            con.executescript(SCHEMA)
            con.execute(f"PRAGMA user_version={SCHEMA_VERSION}")

    def backup(self, keep: int = 5) -> Path:
        """Copy the database with SQLite's online backup API; keep the newest `keep` copies."""
        folder = self.path.parent / "backups"
        folder.mkdir(exist_ok=True)
        target = folder / f"intentiq-{datetime.now():%Y%m%d-%H%M%S-%f}.db"
        src, dst = self.connect(), sqlite3.connect(target)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        for old in sorted(folder.glob("intentiq-*.db"))[:-keep]:
            old.unlink(missing_ok=True)
        return target
