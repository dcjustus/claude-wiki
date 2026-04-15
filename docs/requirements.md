# Requirements

## Purpose

A personal, local knowledge wiki that stores concepts and the semantic relationships between them, browsable through a terminal UI.

## Functional Requirements

### Concept Management
- Concepts are identified by a slug (lowercase, hyphen-separated ID)
- Each concept has a short plain-text description
- Each concept may have an extended Markdown notes file

### Relationship Management
- Relationships are directed edges between two concepts
- Each relationship has a type from a fixed vocabulary:
  - `broader` — the target is a more general concept
  - `narrower` — the target is a more specific concept
  - `related` — a loose, non-hierarchical association
  - `type` — the source is an instance of the target type
  - `instance` — the target is a concrete instance of the source type

### TUI Browser
- List all concepts in alphabetical order in a sidebar
- Live-filter the concept list by typing a search string
- Select a concept to view its description, relationships, and Markdown notes
- Navigate directly to a related concept by clicking or selecting a relationship entry
- Maintain backward navigation history (Back key)
- Keyboard-driven operation with discoverable bindings shown in the footer

## Non-Functional Requirements

- Runs entirely offline; no network access required
- Data stored as plain-text files (JSONL + Markdown) for easy hand-editing and version control
- Startup time should be fast for graphs up to a few thousand concepts
- Dependencies: Python 3.10+, Textual ≥ 0.50.0
