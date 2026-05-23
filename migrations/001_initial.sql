-- Migration 001: Initial schema
--
-- Two tables: concepts (nodes) and relationships (directed edges).
-- The server is the only process that reads or writes this database.

CREATE TABLE IF NOT EXISTS concepts (
    id          TEXT PRIMARY KEY,
    description TEXT NOT NULL DEFAULT '',
    notes       TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS relationships (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    from_id TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    to_id   TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    type    TEXT NOT NULL CHECK(type IN ('broader','narrower','related','type','instance')),
    UNIQUE(from_id, to_id, type)
);

-- Speed up the two most common relationship lookups: "what does X point to?"
-- and "what points to X?"
CREATE INDEX IF NOT EXISTS idx_rel_from ON relationships(from_id);
CREATE INDEX IF NOT EXISTS idx_rel_to   ON relationships(to_id);

-- Track which migration files have been applied so re-running migrate.py is safe.
CREATE TABLE IF NOT EXISTS _migrations (
    filename  TEXT PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT (datetime('now'))
);
