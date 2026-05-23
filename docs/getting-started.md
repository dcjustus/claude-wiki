# Getting Started

This guide walks you through setting up and running every component of claude-wiki.

---

## Prerequisites

- Python 3.14 or later
- [uv](https://docs.astral.sh/uv/) (Python package manager)

Install dependencies:

```bash
uv sync
```

---

## Step 1: Create the database

The database (`wiki.db`) is not included in the repository. Run the migration script once to create it and import the existing concept data:

```bash
uv run migrate.py
```

You should see:
```
Database: .../wiki.db
Applying migrations…
  apply 001_initial.sql
Importing concepts…
  18 concepts imported
Importing relationships…
  25 relationships imported
Done.
```

It is safe to run `migrate.py` multiple times — it skips already-applied migrations and updates existing concepts rather than duplicating them.

---

## Step 2: Start the API server

The server must be running before you can use any client.

```bash
uv run uvicorn server.main:app --reload
```

- `--reload` restarts the server automatically when you edit server code.
- The server starts at `http://localhost:8000`.
- Visit `http://localhost:8000/docs` in a browser to see the interactive API explorer.

To use a different database file:

```bash
WIKI_DB=path/to/other.db uv run uvicorn server.main:app
```

> **Note:** The `WIKI_DB` environment variable is not yet wired up to `server/main.py` in the initial implementation. The server uses `wiki.db` in the project root by default. You can change this by editing `server/main.py` and passing a `db_path` to `create_app()`.

---

## Step 3: Use the TUI

With the server running, open a second terminal:

```bash
uv run python -m tui
```

Keyboard shortcuts:
- `↑` / `↓` — navigate concepts
- `Enter` — select / follow a relationship
- `/` — focus the search box
- `←` or `Backspace` — go back
- `q` — quit

To connect to a server on a different address:

```bash
WIKI_SERVER_URL=http://localhost:9000 uv run python -m tui
```

---

## Step 4: Use the CLI

```bash
# List all concepts
uv run python -m cli list

# Get details for a concept
uv run python -m cli get python

# Add a new concept
uv run python -m cli add algorithm "A step-by-step procedure for solving a problem"

# Link two concepts
uv run python -m cli link python language instance

# Delete a concept
uv run python -m cli delete algorithm
```

See all commands and options:

```bash
uv run python -m cli --help
uv run python -m cli get --help
```

---

## Step 5: Use the Web UI

Start the web client on port 8001 (the API server must be on port 8000):

```bash
uv run python -m webclient
```

Open `http://localhost:8001` in a browser. Click any concept to see its details and relationships.

---

## Running the Tests

```bash
# All tests except end-to-end (fast, no server needed)
uv run pytest -m "not e2e"

# Just unit tests (fastest — under 1 second)
uv run pytest tests/server/unit/ tests/tui/unit/ tests/cli/unit/

# Contract tests (schemathesis schema conformance)
uv run pytest tests/server/contract/

# Integration tests (real DB, no real server)
uv run pytest tests/server/integration/

# End-to-end tests (starts a real server subprocess)
uv run pytest tests/end_to_end/

# Coverage report
uv run pytest -m "not e2e" --cov=server --cov=tui --cov=cli --cov-report=term-missing
```

See [testing-guide.md](testing-guide.md) for an explanation of each test category.

---

## Troubleshooting

**"Cannot reach server at http://localhost:8000"**
The TUI or CLI is running but the server is not. Start the server first (`uvicorn server.main:app`).

**"No concepts found"**
Run `uv run migrate.py` to create and populate `wiki.db`.

**`ModuleNotFoundError: No module named 'server'`**
Make sure you are running commands from the project root directory (where `pyproject.toml` is).

**`uv run pytest` fails to find test files**
Check that you have `__init__.py` files in the test directories. See `tests/` and its subdirectories.
