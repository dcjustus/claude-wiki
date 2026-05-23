# Specification

This document defines the canonical interface for claude-wiki. The REST API is the primary interface — all clients must conform to it.

---

## REST API

The full, interactive specification is served at `http://localhost:8000/docs` when the server is running. The machine-readable OpenAPI schema is at `http://localhost:8000/openapi.json`.

See [api-reference.md](api-reference.md) for a complete endpoint listing with examples.

---

## Data Formats

### Concept (API response)

```json
{"id": "python", "description": "A high-level programming language", "notes": "# Python\n..."}
```

| Field | Type | Notes |
|-------|------|-------|
| `id` | string | Lowercase hyphen-slug, e.g. `"machine-learning"`. Pattern: `^[a-z][a-z0-9-]*$` |
| `description` | string | 1–500 characters |
| `notes` | string | Markdown text (may be empty string) |

### Relationship (API response)

```json
{"id": 1, "from_id": "python", "to_id": "language", "type": "instance"}
```

| Field | Type | Notes |
|-------|------|-------|
| `id` | integer | Auto-assigned by the server |
| `from_id` | string | Source concept ID |
| `to_id` | string | Target concept ID |
| `type` | string | One of the five relationship types below |

### Allowed Relationship Types

| Type | Meaning |
|------|---------|
| `broader` | Source is a subtype of target (`cat → animal`) |
| `narrower` | Source is more general than target (`animal → cat`) |
| `related` | Loose association without hierarchy |
| `type` | Source is a type of target |
| `instance` | Source is a specific instance of target |

---

## Database Schema

See [database.md](database.md) for the full SQLite schema.

```
concepts(id TEXT PK, description TEXT, notes TEXT)
relationships(id INTEGER PK AUTOINCREMENT, from_id TEXT FK, to_id TEXT FK, type TEXT)
```

---

## TUI Layout

```
┌─ Header: "Concept Graph" ─────────────────────────────────────────────┐
│ ┌─ left (28 cols) ──────┐ ┌─ right (remaining) ──────────────────────┐│
│ │ [Filter concepts… ]   │ │  <ConceptName>                           ││
│ │                       │ │  <description>                           ││
│ │  concept-a            │ ├──────────────────────────────────────────┤│
│ │  concept-b  ◀ cursor  │ │  Relationships                           ││
│ │  concept-c            │ │   broader   → parent-concept             ││
│ │  …                    │ │   related   → sibling-concept            ││
│ │                       │ │   related   ← other-concept              ││
│ │                       │ ├──────────────────────────────────────────┤│
│ │                       │ │  <Markdown notes (scrollable)>           ││
│ └───────────────────────┘ └──────────────────────────────────────────┘│
│ Footer: key bindings                                                   │
└────────────────────────────────────────────────────────────────────────┘
```

## TUI Keyboard Bindings

| Key | Action |
|-----|--------|
| `↑` / `↓` | Move cursor in focused list |
| `Enter` / click | Select concept / follow relation |
| `←` / `Backspace` | Go back in navigation history |
| `/` | Focus the search/filter input |
| `Escape` | Return focus to concept list |
| `Tab` | Move focus to relationship list |
| `q` | Quit |

## TUI Relationship Display

- Outgoing relationships shown first, labelled "── outgoing ──"
- Incoming relationships follow, labelled "── incoming ──"
- Colour-coded by type: yellow=broader, green=narrower, cyan=related, magenta=type, blue=instance
- Separator rows are dimmed and non-navigable
- Selecting a relationship entry navigates to the linked concept

---

## Environment Variables

| Variable | Default | Used by |
|----------|---------|---------|
| `WIKI_SERVER_URL` | `http://localhost:8000` | TUI, CLI |
| `WIKI_DB` | `wiki.db` (project root) | migrate.py |

---

## Legacy Data Format (pre-migration)

The JSONL files in `data/` are the original data source. They are kept for reference and as the input to `migrate.py`. After migration they are read-only.

`data/concepts.jsonl` — one object per line: `{"id": "...", "description": "..."}`

`data/relationships.jsonl` — one object per line: `{"from": "...", "to": "...", "type": "..."}`

`concepts/<id>.md` — optional extended notes per concept (now stored in the `notes` column)
