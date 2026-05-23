# Database

> **Audience:** Someone learning about relational databases and SQL for the first time. This document explains the schema, constraints, and migration system used by claude-wiki.

---

## What is SQLite?

SQLite is a relational database stored as a single file (`wiki.db`). Unlike databases like PostgreSQL or MySQL, it has no separate server process — the application opens the file directly. This makes it simple to set up and easy to inspect.

You can open the database in a terminal with:
```bash
sqlite3 wiki.db
.tables        -- list all tables
.schema        -- show all CREATE TABLE statements
SELECT * FROM concepts LIMIT 5;
```

---

## The Schema

The full schema lives in `migrations/001_initial.sql`. Here it is with explanations:

```sql
CREATE TABLE IF NOT EXISTS concepts (
    id          TEXT PRIMARY KEY,
    description TEXT NOT NULL DEFAULT '',
    notes       TEXT NOT NULL DEFAULT ''
);
```

**`id TEXT PRIMARY KEY`**
The concept's slug (e.g. `"python"`) is the primary key. Every row must have a unique `id`. Using the slug directly as the primary key means we can write URLs like `/concepts/python` naturally — no need to look up a separate numeric ID.

**`description TEXT NOT NULL DEFAULT ''`**
A one-sentence description. `NOT NULL` means this column can never be empty (NULL). `DEFAULT ''` means if you insert a row without providing a description, it becomes an empty string rather than an error.

**`notes TEXT NOT NULL DEFAULT ''`**
Extended Markdown notes. Stored directly in the `concepts` table rather than in a separate table. For the scale of this application (thousands of concepts), this is simpler and fast enough — a join would add complexity without real benefit.

---

```sql
CREATE TABLE IF NOT EXISTS relationships (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    from_id TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    to_id   TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    type    TEXT NOT NULL CHECK(type IN ('broader','narrower','related','type','instance')),
    UNIQUE(from_id, to_id, type)
);
```

**`id INTEGER PRIMARY KEY AUTOINCREMENT`**
An auto-incrementing integer. Every new relationship gets the next available number. Unlike concepts, relationships don't have a natural unique identifier, so we generate one.

**`REFERENCES concepts(id) ON DELETE CASCADE`**
A *foreign key constraint*. It means `from_id` must match an existing concept's `id`. If you delete concept `"python"`, all relationships where `from_id = 'python'` or `to_id = 'python'` are automatically deleted. This keeps the graph consistent without any application code.

**`CHECK(type IN ('broader','narrower','related','type','instance'))`**
A *check constraint*. SQLite will reject any `INSERT` or `UPDATE` that sets `type` to a value not in this list. This is a second line of defence after Pydantic validation — even if a bug bypasses the API, the database will refuse the bad data.

**`UNIQUE(from_id, to_id, type)`**
Prevents duplicate relationships. The same pair of concepts can have multiple relationship types (e.g., `python → language` could be both `instance` and `related`), but not two identical edges.

---

```sql
CREATE INDEX IF NOT EXISTS idx_rel_from ON relationships(from_id);
CREATE INDEX IF NOT EXISTS idx_rel_to   ON relationships(to_id);
```

Indexes make specific queries faster. Without the index on `from_id`, finding "all relationships where `from_id = 'python'"` requires scanning every row in the table. With the index, SQLite can jump directly to the matching rows. The two most common queries are:
- "What does concept X point to?" (outgoing) → `idx_rel_from`
- "What points to concept X?" (incoming) → `idx_rel_to`

---

## What is a Migration?

A *migration* is a script that changes the database schema in a controlled, tracked way.

**Why not just edit the schema directly?** If you change `001_initial.sql` after anyone has already run it, their existing database won't change — the file on disk has already been processed. Migrations solve this by:

1. Numbering scripts (`001_`, `002_`, …) so they run in order.
2. Recording which scripts have already been applied in a special `_migrations` table.
3. Skipping scripts that have already run.

This means you can run `python migrate.py` ten times safely — it will only apply scripts that haven't been applied yet.

---

## The Migration Tracking Table

```sql
CREATE TABLE IF NOT EXISTS _migrations (
    filename   TEXT PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT (datetime('now'))
);
```

`migrate.py` checks this table before applying each `.sql` file. If a file's name is already in `_migrations`, it skips it. After applying a file, it inserts a row recording the filename and timestamp.

---

## Adding a New Migration

If you need to add a column or table in the future:

1. Create `migrations/002_add_timestamps.sql` (use the next number).
2. Write your `ALTER TABLE` or `CREATE TABLE` statement in that file.
3. Run `python migrate.py`.

Never modify an existing migration file after it has been run. Create a new one instead. This preserves the history of what changed and when.

---

## JSONL to SQLite Import

`migrate.py` also imports the original concept data from:
- `data/concepts.jsonl` — one `{"id": ..., "description": ...}` per line
- `data/relationships.jsonl` — one `{"from": ..., "to": ..., "type": ...}` per line
- `concepts/*.md` — extended notes per concept (stored in the `notes` column)

This import is idempotent: running it again updates existing rows rather than failing with a duplicate key error (via `INSERT ... ON CONFLICT DO UPDATE`).

---

## Schema Diagram

```mermaid
erDiagram
    concepts {
        TEXT id PK
        TEXT description
        TEXT notes
    }

    relationships {
        INTEGER id PK
        TEXT from_id FK
        TEXT to_id FK
        TEXT type
    }

    concepts ||--o{ relationships : "from_id"
    concepts ||--o{ relationships : "to_id"
```

Each concept can appear as `from_id` in many relationships (outgoing edges) and as `to_id` in many relationships (incoming edges). This is a directed graph stored in a relational database.
