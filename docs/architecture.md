# Architecture

## Overview

The application is a single-file Python TUI (`tui.py`) backed by two plain-text data stores. There is no database, no server, and no build step.

```
claude-wiki/
├── tui.py              # Entry point + entire application
├── requirements.txt    # Python dependencies (Textual)
├── data/
│   ├── concepts.jsonl      # Concept nodes
│   └── relationships.jsonl # Directed edges between concepts
└── concepts/
    └── <id>.md         # Optional extended Markdown notes per concept
```

## Components

### `ConceptGraph` (data layer)

Loaded once at startup. Holds three in-memory structures:

| Attribute   | Type                        | Contents                            |
|-------------|-----------------------------|-------------------------------------|
| `concepts`  | `dict[str, dict]`           | id → concept record                 |
| `outgoing`  | `dict[str, list[dict]]`     | id → list of outgoing relationships |
| `incoming`  | `dict[str, list[dict]]`     | id → list of incoming relationships |

`get_notes(name)` returns the content of `concepts/<name>.md` if it exists, otherwise synthesises a minimal Markdown snippet from the description field.

### `ConceptApp` (Textual App)

Single-screen layout composed of:

| Widget ID        | Type                  | Role                                  |
|------------------|-----------------------|---------------------------------------|
| `#search`        | `Input`               | Live-filter text box                  |
| `#concept-list`  | `ListView`            | Alphabetical concept list             |
| `#detail-header` | `Static`              | Name + description of selected concept|
| `#rel-list`      | `ListView`            | Outgoing and incoming relationships   |
| `#notes-scroll`  | `ScrollableContainer` | Scrollable wrapper for notes          |
| `#notes`         | `Markdown`            | Rendered Markdown notes               |

### Navigation history

A simple Python list (`_history`) acts as a stack. `show_concept(name)` pushes the current concept before switching. `action_go_back()` pops and navigates without pushing again (`add_history=False`).

## Data Flow

```
Startup
  └─ ConceptGraph._load()
       ├─ reads data/concepts.jsonl  → self.concepts
       └─ reads data/relationships.jsonl → self.outgoing, self.incoming

User selects concept
  └─ show_concept(name)
       ├─ updates #detail-header (name + description)
       ├─ rebuilds #rel-list from outgoing[name] + incoming[name]
       ├─ reads concepts/<name>.md (or falls back to description)
       │    → updates #notes Markdown widget
       └─ syncs #concept-list cursor to name
            (clears search filter if name would be hidden)

User types in #search
  └─ on_input_changed → _fill_concept_list(query)
       └─ rebuilds #concept-list with matching names only

User clicks relationship entry  (name starts with "goto:")
  └─ on_list_view_selected → show_concept(target)
```

## Dependency

| Package  | Version  | Purpose                     |
|----------|----------|-----------------------------|
| textual  | ≥ 0.50.0 | Terminal UI framework       |

No other third-party dependencies. Standard library only (`json`, `collections`, `pathlib`).
