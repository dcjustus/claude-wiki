# Specification

## Data Formats

### `data/concepts.jsonl`
One JSON object per line. Required fields:

| Field         | Type   | Description                        |
|---------------|--------|------------------------------------|
| `id`          | string | Unique slug (e.g. `"compiled-language"`) |
| `description` | string | One-sentence plain-text description |

Example:
```json
{"id": "python", "description": "A high-level, interpreted programming language known for readability"}
```

### `data/relationships.jsonl`
One JSON object per line. Required fields:

| Field  | Type   | Description                              |
|--------|--------|------------------------------------------|
| `from` | string | Source concept ID                        |
| `to`   | string | Target concept ID                        |
| `type` | string | Relationship type (see allowed values below) |

Allowed `type` values: `broader`, `narrower`, `related`, `type`, `instance`

Example:
```json
{"from": "python", "to": "interpreted-language", "type": "broader"}
```

### `concepts/<id>.md`
Optional extended notes for a concept. If present, its full content is rendered as Markdown in the notes panel. If absent, the panel falls back to the concept's `description` field.

## UI Layout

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

## Keyboard Bindings

| Key              | Action                            |
|------------------|-----------------------------------|
| `↑` / `↓`        | Move cursor in focused list       |
| `Enter` / click  | Select concept / follow relation  |
| `←` / `Backspace`| Go back in navigation history     |
| `/`              | Focus the search/filter input     |
| `Escape`         | Return focus to concept list      |
| `Tab`            | Move focus to relationship list   |
| `q`              | Quit                              |

## Relationship Display

- Outgoing relationships are shown first, labelled "── outgoing ──"
- Incoming relationships follow, labelled "── incoming ──"
- Each entry is colour-coded by relationship type (yellow=broader, green=narrower, cyan=related, magenta=type, blue=instance)
- Separator rows are dimmed and non-navigable
- Clicking/selecting a relationship entry navigates to the linked concept
