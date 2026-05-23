# Architecture

> **Audience:** This document is written for someone early in their computer science education who understands Python basics but has not built a multi-component system before. It explains not just *what* the architecture is but *why* it was designed this way.

## What changed and why

The original claude-wiki was a single Python file (`tui.py`) that read data directly from files on disk. That design is simple and works fine for one interface. But it has a problem: if you want to add a web interface, a command-line tool, *and* a terminal UI, each one has to duplicate all the code that reads and writes data. When you later fix a bug in that code, you have to fix it in three places.

The new design solves this by separating the *data layer* from the *presentation layer*:

- One server process owns the database and serves data over a network API.
- Multiple clients (TUI, web, CLI) talk to that server. None of them touch the database directly.

This pattern is called **client-server architecture**. It is one of the most important design patterns in software engineering.

---

## Component Overview

```mermaid
graph TB
    DB[(wiki.db\nSQLite)]

    subgraph Server["REST API Server  :8000"]
        REPO[repository.py\nSQL queries]
        MODELS[models.py\nPydantic schemas]
        ROUTER[routers/\nHTTP handlers]
        REPO --> DB
        ROUTER --> REPO
        ROUTER --> MODELS
    end

    TUI["TUI Client\npython -m tui"]
    WEB["Web Client\npython -m webclient"]
    CLI["CLI Client\npython -m cli"]

    TUI -->|HTTP REST| Server
    WEB -->|HTTP REST| Server
    CLI -->|HTTP REST| Server
```

**Key rule:** The server is the *only* component that reads or writes `wiki.db`. Every other component gets data by asking the server.

---

## Why REST?

REST (Representational State Transfer) is a style of designing network APIs. Each resource (a concept, a relationship) has a URL. You use standard HTTP methods to operate on it:

| HTTP Method | What it means | Example |
|-------------|---------------|---------|
| `GET` | Read | `GET /concepts/python` |
| `POST` | Create | `POST /concepts` |
| `PUT` | Replace | `PUT /concepts/python` |
| `PATCH` | Partial update | `PATCH /concepts/python` |
| `DELETE` | Delete | `DELETE /concepts/python` |

REST was chosen because:

1. **Self-documenting** — FastAPI generates an interactive docs page at `/docs` automatically.
2. **Language-agnostic** — any programming language can call an HTTP API.
3. **Stateless** — each request contains everything the server needs. No session to manage.
4. **Testable** — you can test the API with `curl` from a terminal without writing any code.

---

## Layer-by-layer Walkthrough

### Layer 1: The Database (`wiki.db`)

SQLite is a file-based database — the entire database is a single file on disk. Unlike databases like PostgreSQL or MySQL, SQLite requires no server process of its own.

The database has two tables:

```
concepts(id TEXT PRIMARY KEY, description TEXT, notes TEXT)
relationships(id INTEGER, from_id TEXT, to_id TEXT, type TEXT)
```

See [database.md](database.md) for the full schema with explanations.

### Layer 2: The Repository (`server/repository.py`)

The repository is a Python class that contains every SQL query in the application. Route handlers call repository methods; they never write SQL themselves.

```
route handler calls:  repo.get_concept("python")
repository runs:      SELECT id, description, notes FROM concepts WHERE id = ?
repository returns:   Concept(id="python", description="...", notes="...")
```

Separating SQL into a dedicated class makes it easy to unit-test queries without starting an HTTP server, and makes the codebase easy to scan — all data access is in one file.

### Layer 3: The Models (`server/models.py`)

Pydantic models define the *shape* of data moving in and out of the API. FastAPI uses them to:
- Validate request bodies (return 422 automatically if the body is wrong)
- Serialise response objects to JSON
- Generate the OpenAPI schema at `/openapi.json`

The models are the **shared contract** between the server and every client. If you change a model, all clients must be updated.

### Layer 4: The Routers (`server/routers/`)

Route handlers receive HTTP requests, call the repository, and return responses. They contain no SQL and no business logic — just the mapping from HTTP to repository methods.

### Layer 5: The Clients

Each client is an independent program:

| Client | File | Transport | Framework |
|--------|------|-----------|-----------|
| TUI | `tui/` | `httpx.AsyncClient` | Textual |
| Web UI | `webclient/` | `httpx.Client` | FastAPI + Jinja2 |
| CLI | `cli/` | `httpx.Client` | Typer |

All clients read `WIKI_SERVER_URL` from the environment (default `http://localhost:8000`).

---

## Data Flow: "What happens when I press Enter on a concept in the TUI?"

This walkthrough traces a single user action across the full stack.

```mermaid
sequenceDiagram
    participant User
    participant TUI as TUI (tui/app.py)
    participant API as API Client (tui/api_client.py)
    participant Server as Server (server/routers/)
    participant Repo as Repository (server/repository.py)
    participant DB as SQLite (wiki.db)

    User->>TUI: Press Enter on "python"
    TUI->>API: await api.get_concept("python")
    API->>Server: GET /concepts/python
    Server->>Repo: repo.get_concept("python")
    Repo->>DB: SELECT id, description, notes FROM concepts WHERE id = 'python'
    DB-->>Repo: row data
    Repo-->>Server: Concept(id="python", ...)
    Server-->>API: 200 OK  {"id": "python", "description": "...", "notes": "..."}
    API-->>TUI: Concept object
    TUI->>API: await api.get_relationships("python")
    API->>Server: GET /concepts/python/relationships
    Server-->>API: 200 OK  {outgoing: [...], incoming: [...]}
    API-->>TUI: ConceptRelationships object
    TUI-->>User: Updates the detail panel (name, description, relationships, notes)
```

Each arrow in this diagram crosses a layer boundary. The TUI never knows about SQL. The server never knows about Textual widgets. This is the core benefit of layered architecture: each layer only needs to understand the layer immediately above and below it.

---

## Project Layout

```
claude-wiki/
├── wiki.db                  # SQLite database (created by migrate.py)
├── migrate.py               # One-time import: JSONL → SQLite
├── migrations/
│   └── 001_initial.sql      # SQL schema
│
├── server/                  # REST API (FastAPI)
│   ├── main.py              # App factory, mounts routers
│   ├── database.py          # DB connection management
│   ├── models.py            # Pydantic request/response models
│   ├── repository.py        # All SQL queries
│   └── routers/
│       ├── concepts.py      # /concepts routes
│       └── relationships.py # /relationships routes
│
├── tui/                     # Terminal UI client (Textual)
│   ├── api_client.py        # httpx wrapper
│   ├── app.py               # ConceptApp
│   └── main.py              # Entry point
│
├── cli/                     # Command-line client (Typer)
│   └── main.py
│
├── webclient/               # Web UI client (Jinja2)
│   ├── main.py
│   ├── templates/
│   └── static/
│
└── tests/
    ├── conftest.py          # Shared fixtures
    ├── server/
    │   ├── unit/            # Fast, isolated tests
    │   ├── contract/        # Schema conformance tests
    │   └── integration/     # Full request→DB→response tests
    ├── tui/unit/            # TUI unit tests (mocked server)
    ├── cli/unit/            # CLI unit tests (mocked server)
    └── end_to_end/          # Tests with a real server subprocess
```

---

## Dependencies

| Package | Purpose | Used by |
|---------|---------|---------|
| `fastapi` | HTTP framework, auto-generates OpenAPI schema | Server |
| `uvicorn` | ASGI server to run FastAPI | Server |
| `aiosqlite` | Async SQLite driver | Server |
| `pydantic` | Data validation and serialisation | Server (via FastAPI) |
| `httpx` | HTTP client | TUI, CLI |
| `textual` | Terminal UI framework | TUI |
| `typer` | CLI framework | CLI |
| `jinja2` | HTML template engine | Web client |
| `schemathesis` | Contract testing from OpenAPI schema | Dev/tests |
| `pytest-asyncio` | Async test support | Dev/tests |
