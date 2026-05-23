# claude-wiki

A local, offline concept-graph wiki. Concepts and their semantic relationships are stored as plain-text files and browsable through four different interfaces.

## Setup

```bash
uv sync
```

The app requires a running REST API server for all clients except the standalone TUI:

```bash
uvicorn server.main:app
```

## Viewing content

### 1. TUI (terminal UI)

Browse concepts interactively in the terminal. Standalone — does not need the server.

```bash
uv run tui.py
```

| Key | Action |
|-----|--------|
| `/` | Focus search |
| `Tab` | Cycle panels |
| `Backspace` | Go back |
| `q` | Quit |

### 2. Web client

Browser-based UI. Requires the server to be running.

```bash
uvicorn webclient.main:app --port 8001
```

Then open `http://localhost:8001`.

### 3. CLI (list / get / add)

Command-line client for scripting and quick lookups. Requires the server.

```bash
python -m cli list                          # list all concepts
python -m cli get <id>                      # show a concept
python -m cli add <id> "description"        # add a concept
python -m cli link <from> <to> <type>       # add a relationship
python -m cli delete <id>                   # delete a concept
```

### 4. Desktop GUI

Native desktop window using customtkinter. Requires the server.

```bash
uv run python -m gui
```

## Data

| File | Contents |
|------|----------|
| `data/concepts.jsonl` | Concept nodes (`id` + `description`) |
| `data/relationships.jsonl` | Directed edges (`from` / `to` / `type`) |
| `concepts/<id>.md` | Optional extended Markdown notes per concept |

Relationship types: `broader`, `narrower`, `related`, `type`, `instance`
