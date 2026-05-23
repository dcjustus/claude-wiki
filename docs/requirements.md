# Requirements

## Purpose

A personal, local knowledge wiki that stores concepts and the semantic relationships between them, accessible through multiple interfaces: a terminal UI, a web browser, and a command-line tool.

---

## Functional Requirements

### Concept Management

- Concepts are identified by a slug (lowercase, hyphen-separated ID, e.g. `machine-learning`)
- Each concept has a short plain-text description (1–500 characters)
- Each concept may have extended Markdown notes
- Concepts can be created, read, updated (full and partial), and deleted via the API

### Relationship Management

- Relationships are directed edges between two concepts
- Each relationship has a type from a fixed vocabulary:
  - `broader` — the target is a more general concept
  - `narrower` — the target is a more specific concept
  - `related` — a loose, non-hierarchical association
  - `type` — the source is a type of the target
  - `instance` — the source is a concrete instance of the target
- Deleting a concept automatically removes all its relationships
- Duplicate relationships (same from/to/type) are rejected

### REST API Server

- A single server process owns the database and exposes all data via HTTP
- All clients communicate exclusively through the API; none touch the database directly
- The API is documented via an OpenAPI schema (available at `/docs` and `/openapi.json`)
- Liveness endpoint at `/health` for monitoring and test setup

### TUI Browser

- List all concepts in alphabetical order in a sidebar
- Live-filter the concept list by typing a search string
- Select a concept to view its description, relationships, and Markdown notes
- Navigate directly to a related concept by clicking or selecting a relationship entry
- Maintain backward navigation history (Back key)
- Keyboard-driven operation with discoverable bindings shown in the footer

### Web UI

- HTML page listing all concepts with links to their detail pages
- Concept detail page showing description, outgoing/incoming relationships, and notes
- Server-side rendered using Jinja2 templates

### CLI

- `list` — print all concepts
- `get <id>` — print concept details and relationships
- `add <id> <description>` — create a concept
- `delete <id>` — delete a concept
- `link <from> <to> <type>` — create a relationship

---

## Non-Functional Requirements

- Runs entirely offline; no internet access required
- Data stored in SQLite (`wiki.db`) for reliability and query performance
- The server is the single source of truth; clients are interchangeable
- Fast response times for graphs up to a few thousand concepts
- Dependencies: Python 3.14+, FastAPI, Textual, Typer, httpx, aiosqlite, Jinja2
