# CLAUDE.md

## Project

**claude-wiki** is a local, offline concept-graph wiki with a terminal UI. Concepts and their semantic relationships are stored as plain-text files and browsed through a Textual TUI.

## Documentation

| Document | Contents |
|---|---|
| [docs/requirements.md](docs/requirements.md) | Functional and non-functional requirements |
| [docs/specification.md](docs/specification.md) | Data formats, UI layout, keyboard bindings |
| [docs/architecture.md](docs/architecture.md) | Component design, data flow, dependency list |

## Project Layout

```
tui.py                  # Single-file entry point (run with: python tui.py)
requirements.txt        # pip dependencies
data/concepts.jsonl     # Concept nodes (id + description)
data/relationships.jsonl# Directed edges (from / to / type)
concepts/<id>.md        # Optional extended Markdown notes per concept
docs/                   # Project documentation
```

## Running

```bash
pip install -r requirements.txt
python tui.py
```

## Key Conventions

- Concept IDs are lowercase hyphen-separated slugs matching filenames in `concepts/`
- Relationship types are limited to: `broader`, `narrower`, `related`, `type`, `instance`
- All application logic lives in `tui.py`; keep it as a single file unless complexity demands otherwise
