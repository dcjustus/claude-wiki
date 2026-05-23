# API Reference

The claude-wiki REST API is served by the server component at `http://localhost:8000` by default.

An interactive version of this documentation (with a "Try it out" button for every endpoint) is available at `http://localhost:8000/docs` when the server is running. The raw OpenAPI schema is at `http://localhost:8000/openapi.json`.

---

## Base URL

```
http://localhost:8000
```

Change this with the `WIKI_SERVER_URL` environment variable used by the TUI and CLI clients.

---

## Error Format

All error responses use this JSON shape (FastAPI default):

```json
{"detail": "Concept 'foo' not found"}
```

| Status | Meaning |
|--------|---------|
| 200 | OK |
| 201 | Created |
| 204 | No Content (successful delete) |
| 400 | Bad request (malformed JSON body) |
| 404 | Resource not found |
| 409 | Conflict (duplicate ID or relationship) |
| 422 | Validation error (wrong field types, slug pattern violation, etc.) |

---

## Utility

### `GET /health`

Liveness check. Returns `{"status": "ok"}` when the server is running.

```bash
curl http://localhost:8000/health
# → {"status":"ok"}
```

---

## Concepts

### `GET /concepts`

List all concepts sorted alphabetically. Does not include notes (to keep the payload small).

```bash
curl http://localhost:8000/concepts
```

Response `200 OK`:
```json
[
  {"id": "algorithm", "description": "A step-by-step procedure"},
  {"id": "python", "description": "A high-level programming language"}
]
```

---

### `POST /concepts`

Create a new concept.

```bash
curl -X POST http://localhost:8000/concepts \
  -H "Content-Type: application/json" \
  -d '{"id": "algorithm", "description": "A step-by-step procedure for solving a problem"}'
```

Request body:

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `id` | string | yes | Lowercase hyphen-slug, e.g. `"machine-learning"`. Pattern: `^[a-z][a-z0-9-]*$` |
| `description` | string | yes | 1–500 characters |
| `notes` | string | no | Extended Markdown (default `""`) |

Response `201 Created`:
```json
{"id": "algorithm", "description": "A step-by-step procedure for solving a problem", "notes": ""}
```

Errors: `409` if the ID already exists, `422` if the slug format is invalid.

---

### `GET /concepts/{id}`

Get a single concept including its notes.

```bash
curl http://localhost:8000/concepts/python
```

Response `200 OK`:
```json
{"id": "python", "description": "A high-level programming language", "notes": "# Python\n\nCreated by Guido van Rossum..."}
```

Error: `404` if not found.

---

### `PUT /concepts/{id}`

Replace all mutable fields of a concept.

```bash
curl -X PUT http://localhost:8000/concepts/python \
  -H "Content-Type: application/json" \
  -d '{"description": "Updated description", "notes": "# New notes"}'
```

Request body:

| Field | Type | Required |
|-------|------|----------|
| `description` | string | yes |
| `notes` | string | yes |

Response `200 OK`: the updated concept.

Error: `404` if not found.

---

### `PATCH /concepts/{id}`

Update only the fields you provide. Omitted fields are unchanged.

```bash
curl -X PATCH http://localhost:8000/concepts/python \
  -H "Content-Type: application/json" \
  -d '{"notes": "# Updated notes only"}'
```

Request body: all fields are optional.

| Field | Type |
|-------|------|
| `description` | string or omit |
| `notes` | string or omit |

Response `200 OK`: the updated concept.

Error: `404` if not found.

---

### `DELETE /concepts/{id}`

Delete a concept. All relationships involving this concept are deleted automatically (ON DELETE CASCADE).

```bash
curl -X DELETE http://localhost:8000/concepts/python
```

Response `204 No Content`.

Error: `404` if not found.

---

### `GET /concepts/{id}/relationships`

Get all relationships involving a concept, split into outgoing and incoming.

```bash
curl http://localhost:8000/concepts/python/relationships
```

Response `200 OK`:
```json
{
  "concept_id": "python",
  "outgoing": [
    {"id": 1, "from_id": "python", "to_id": "language", "type": "instance"}
  ],
  "incoming": [
    {"id": 2, "from_id": "oop", "to_id": "python", "type": "related"}
  ]
}
```

Error: `404` if concept not found.

---

## Relationships

### `GET /relationships`

List all relationships. Optionally filter by type.

```bash
curl http://localhost:8000/relationships
curl http://localhost:8000/relationships?type=broader
```

Valid values for `type`: `broader`, `narrower`, `related`, `type`, `instance`.

Response `200 OK`:
```json
[
  {"id": 1, "from_id": "python", "to_id": "language", "type": "instance"},
  {"id": 2, "from_id": "animal", "to_id": "biology", "type": "related"}
]
```

---

### `POST /relationships`

Create a directed relationship between two existing concepts.

```bash
curl -X POST http://localhost:8000/relationships \
  -H "Content-Type: application/json" \
  -d '{"from_id": "python", "to_id": "language", "type": "instance"}'
```

Request body:

| Field | Type | Required |
|-------|------|----------|
| `from_id` | string | yes |
| `to_id` | string | yes |
| `type` | string | yes — one of the five valid types |

Response `201 Created`:
```json
{"id": 3, "from_id": "python", "to_id": "language", "type": "instance"}
```

Errors: `404` if either concept does not exist, `409` if the identical relationship already exists, `422` if the type is invalid.

---

### `DELETE /relationships/{rel_id}`

Delete a relationship by its numeric ID (the `id` field returned when creating or listing relationships).

```bash
curl -X DELETE http://localhost:8000/relationships/3
```

Response `204 No Content`.

Error: `404` if not found.

---

## Relationship Types

| Type | Meaning | Example |
|------|---------|---------|
| `broader` | This concept is a subcategory of the target | `cat → animal` |
| `narrower` | The target is a subcategory of this concept | `animal → cat` |
| `related` | Loosely related, no hierarchy | `python → oop` |
| `type` | This concept is a type of the target | `python → programming-language` |
| `instance` | This concept is a specific instance of the target | `python → language` |
