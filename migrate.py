"""
migrate.py — one-time setup script for claude-wiki.

What it does:
1. Opens (or creates) wiki.db in the project root.
2. Applies any SQL migration files in migrations/ that haven't run yet.
3. Imports concept and relationship data from the original JSONL files.
4. Imports extended Markdown notes from concepts/*.md files.

Run once before starting the server for the first time:
    uv run migrate.py

It is safe to run again: migrations and already-imported data are skipped.
"""

import json
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).parent
DB_PATH = ROOT / "wiki.db"
MIGRATIONS_DIR = ROOT / "migrations"
CONCEPTS_JSONL = ROOT / "data" / "concepts.jsonl"
RELATIONSHIPS_JSONL = ROOT / "data" / "relationships.jsonl"
CONCEPTS_DIR = ROOT / "concepts"


def apply_migrations(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS _migrations (
            filename   TEXT PRIMARY KEY,
            applied_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)
    conn.commit()

    applied = {row[0] for row in conn.execute("SELECT filename FROM _migrations")}

    for sql_file in sorted(MIGRATIONS_DIR.glob("*.sql")):
        if sql_file.name in applied:
            print(f"  skip  {sql_file.name} (already applied)")
            continue
        print(f"  apply {sql_file.name}")
        conn.executescript(sql_file.read_text(encoding="utf-8"))
        conn.execute("INSERT INTO _migrations (filename) VALUES (?)", (sql_file.name,))
        conn.commit()


def import_concepts(conn: sqlite3.Connection) -> int:
    if not CONCEPTS_JSONL.exists():
        print("  concepts.jsonl not found — skipping concept import")
        return 0

    count = 0
    for line in CONCEPTS_JSONL.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        record = json.loads(line)
        concept_id = record["id"]
        description = record.get("description", "")

        notes_file = CONCEPTS_DIR / f"{concept_id}.md"
        notes = notes_file.read_text(encoding="utf-8") if notes_file.exists() else ""

        conn.execute(
            """
            INSERT INTO concepts (id, description, notes)
            VALUES (?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                description = excluded.description,
                notes = excluded.notes
            """,
            (concept_id, description, notes),
        )
        count += 1

    conn.commit()
    return count


def import_relationships(conn: sqlite3.Connection) -> int:
    if not RELATIONSHIPS_JSONL.exists():
        print("  relationships.jsonl not found — skipping relationship import")
        return 0

    count = 0
    for line in RELATIONSHIPS_JSONL.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        record = json.loads(line)
        conn.execute(
            """
            INSERT OR IGNORE INTO relationships (from_id, to_id, type)
            VALUES (?, ?, ?)
            """,
            (record["from"], record["to"], record["type"]),
        )
        count += 1

    conn.commit()
    return count


def main() -> None:
    print(f"Database: {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    print("Applying migrations…")
    apply_migrations(conn)

    print("Importing concepts…")
    n_concepts = import_concepts(conn)
    print(f"  {n_concepts} concepts imported")

    print("Importing relationships…")
    n_rels = import_relationships(conn)
    print(f"  {n_rels} relationships imported")

    conn.close()
    print("Done.")


if __name__ == "__main__":
    main()
