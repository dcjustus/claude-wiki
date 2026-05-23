# Testing Guide

> **Audience:** Someone who is learning about software testing for the first time. This guide explains *why* we test, *what kinds of tests exist*, and *how to run them* in this project.

---

## Why test at all?

You could manually test your code by running it and clicking around. But as a project grows, manual testing becomes impossibly slow and error-prone. Automated tests:

- Run in seconds instead of minutes.
- Run the same checks every time — humans get tired and miss things.
- Tell you *exactly* which function broke, not just "something is wrong."
- Give you the confidence to change code without fear of breaking things silently.

---

## The Test Pyramid

The test pyramid is a mental model for how to balance different kinds of tests:

```
        /\
       /  \   End-to-end (E2E)
      /    \  — few, slow, realistic
     /------\
    /        \ Integration
   /          \ — moderate number, catch component interactions
  /------------\
 /              \ Unit
/                \ — many, fast, catch individual functions
```

The pyramid shape tells you: **write lots of unit tests, fewer integration tests, and very few E2E tests.** Each level up is slower and harder to diagnose, but tests something the level below cannot.

This project has four levels:

| Level | Mark | What it tests | Speed |
|-------|------|---------------|-------|
| Unit | `unit` | One function/class in isolation | ~1ms |
| Contract | `contract` | API schema conformance | ~50ms |
| Integration | `integration` | Multiple components working together | ~10ms |
| End-to-end | `e2e` | The whole system as a user would see it | ~5s |

---

## Level 1: Unit Tests

**Definition:** A unit test tests exactly one function or class. Every external dependency (database, network, file system) is replaced by a fake.

**Why?** When a unit test fails, you know the bug is in *that function* — not somewhere else in the stack. This makes failures easy to diagnose and fix.

**Example from this project** (`tests/server/unit/test_unit_models.py`):

```python
def test_rejects_uppercase():
    with pytest.raises(ValidationError):
        ConceptCreate(id="MachineLearning", description="Bad slug")
```

This test checks that our Pydantic model rejects an ID with uppercase letters. It runs in under 1 millisecond and tests exactly one behaviour of `ConceptCreate`.

**Example from this project** (`tests/server/unit/test_unit_repository.py`):

```python
async def test_get_missing_returns_none(repo):
    result = await repo.get_concept("does-not-exist")
    assert result is None
```

This test uses a real in-memory SQLite database (`repo` comes from the `conftest.py` fixture) but no HTTP server. We say it's "unit" rather than "integration" because we're testing the repository *in isolation* from the HTTP layer.

**Where to find them:** `tests/server/unit/`, `tests/tui/unit/`, `tests/cli/unit/`

---

## Level 2: Contract Tests

**Definition:** A contract test verifies that two components agree on the *shape* of their shared interface.

**The problem they solve:** Imagine you change the server to return `concept_id` instead of `id` in a JSON response. The server still works fine. Your unit tests still pass. But every client breaks — because they all expect the field to be called `id`. A contract test catches this.

**How it works in this project:**

FastAPI generates an OpenAPI schema automatically from the Pydantic models and publishes it at `/openapi.json`. The tool [schemathesis](https://schemathesis.readthedocs.io/) reads that schema and runs tests like this:

1. "The schema says `GET /concepts` returns a list of objects with `id` and `description` fields."
2. schemathesis sends a real `GET /concepts` request to the app.
3. schemathesis checks that the response matches the documented shape.
4. schemathesis also generates random valid inputs for `POST` endpoints and verifies the server accepts them.

```mermaid
graph LR
    Models["server/models.py\n(Pydantic)"]
    Schema["/openapi.json\n(OpenAPI)"]
    Tests["schemathesis\n(contract tests)"]
    Server["FastAPI\n(running app)"]

    Models -->|FastAPI generates| Schema
    Tests -->|reads| Schema
    Tests -->|sends requests to| Server
    Tests -->|verifies response matches| Schema
```

**Where to find them:** `tests/server/contract/test_contract_openapi.py`

**What schemathesis output looks like when it fails:**

```
FAILED: Undocumented HTTP status code
  Received: 404
  Documented: 200, 422

Reproduce with:
    curl -X GET http://localhost/concepts/nonexistent
```

This failure means: "The server returned 404, but the API schema doesn't document that as a possible response." The fix is to add `responses={404: {"description": "Not found"}}` to the route definition.

---

## Level 3: Integration Tests

**Definition:** An integration test runs multiple real components together. In this project, integration tests issue real HTTP requests through the full FastAPI application to a real (in-memory) SQLite database.

**Why not just unit tests?** Unit tests verify that each piece works alone. But a correctly-functioning piece can still fail when connected to other correctly-functioning pieces. Integration tests catch:
- Wrong HTTP status codes (route returns 200 instead of 201 for a create operation)
- Missing or renamed JSON fields in responses
- Incorrect cascading behaviour (deleting a concept should also delete its relationships)

**Example** (`tests/server/integration/test_integration_concepts.py`):

```python
async def test_create_then_get_concept(client):
    await client.post("/concepts", json={
        "id": "algorithm",
        "description": "A step-by-step procedure",
    })
    response = await client.get("/concepts/algorithm")
    assert response.status_code == 200
    assert response.json()["description"] == "A step-by-step procedure"
```

The `client` fixture (from `conftest.py`) provides an `httpx.AsyncClient` that uses `ASGITransport`. Requests go directly into the FastAPI app's Python code without any real TCP connection. This is much faster than starting a real server.

**Where to find them:** `tests/server/integration/`

---

## Level 4: End-to-End Tests

**Definition:** E2E tests start the actual server process and run the actual CLI against it. Nothing is mocked.

**What they catch that integration tests cannot:**
- Import errors that prevent the server from starting
- Port binding failures
- Environment variable misconfigurations
- The CLI actually printing correct output

**Example** (`tests/end_to_end/test_e2e_server_cli.py`):

```python
def test_cli_list_shows_seeded_concepts(server):
    result = _run_cli("list", base_url=server)
    assert result.returncode == 0
    assert "python" in result.stdout
```

The `server` fixture starts a real `uvicorn` subprocess on a temporary port, waits for the `/health` endpoint to respond, runs the tests, then kills the process.

**Where to find them:** `tests/end_to_end/`

**Note:** E2E tests are slow (several seconds) and require no other server to be running. Skip them during rapid development with `pytest -m "not e2e"`.

---

## Shared Fixtures (`tests/conftest.py`)

Fixtures are reusable setup functions that pytest discovers automatically. Tests declare which fixtures they need as function parameters.

The fixtures in `tests/conftest.py` form a dependency chain:

```mermaid
graph TD
    db["db fixture\naiosqlite :memory: DB\nwith schema applied"]
    repo["repo fixture\nConceptRepository(db)"]
    client["client fixture\nhttpx.AsyncClient\nusing ASGITransport"]

    db --> repo
    db --> client
```

Using `:memory:` means every test gets a fresh, empty database. Tests cannot accidentally leave data that affects other tests.

---

## How to Run Tests

```bash
# Run everything (except e2e which needs extra setup)
pytest -m "not e2e"

# Run only unit tests (fastest)
pytest tests/server/unit/ tests/tui/unit/ tests/cli/unit/

# Run only contract tests
pytest tests/server/contract/

# Run only integration tests
pytest tests/server/integration/

# Run e2e tests (starts a real server subprocess)
pytest tests/end_to_end/

# Run with coverage report
pytest -m "not e2e" --cov=server --cov=tui --cov=cli --cov-report=term-missing
```

---

## Test File Naming Convention

Every test file is named `test_<type>_<subject>.py` inside `tests/<component>/`:

```
tests/
├── server/
│   ├── unit/
│   │   ├── test_unit_models.py       ← tests server/models.py
│   │   └── test_unit_repository.py  ← tests server/repository.py
│   ├── contract/
│   │   └── test_contract_openapi.py ← tests the full API schema
│   └── integration/
│       ├── test_integration_concepts.py
│       └── test_integration_relationships.py
├── tui/
│   └── unit/
│       └── test_unit_api_client.py  ← tests tui/api_client.py
├── cli/
│   └── unit/
│       └── test_unit_commands.py    ← tests cli/main.py
└── end_to_end/
    └── test_e2e_server_cli.py       ← real server + real CLI
```

---

## What Coverage Measures (and What It Doesn't)

Running `pytest --cov=server` produces a report showing what percentage of lines in `server/` were executed during the tests.

**What coverage tells you:** Which lines of code were run at all.

**What coverage does NOT tell you:**
- Whether the tests checked that the code *did the right thing*.
- Whether edge cases and error paths are tested.
- Whether the tests are testing meaningful behaviour.

A line being covered means it ran. It does not mean it was tested correctly. Coverage is a useful tool for finding *untested* code, not for measuring test quality. Aim for >80% coverage as a floor, not a ceiling.
