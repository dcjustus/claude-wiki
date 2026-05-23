"""
tests/server/contract/test_contract_openapi.py
Type: CONTRACT

What is a contract test?
  When two components talk to each other over an API, they make promises:
  "I will always send a JSON object with these fields" or "I will always return
  a 404 when the resource doesn't exist." A contract test verifies these
  promises are kept.

  In this project the "contract" is the OpenAPI schema that FastAPI generates
  automatically from the Pydantic models. If a route handler returns a field
  that isn't in the schema, or omits a required field, the contract is broken
  and any client following the documented schema will fail.

How schemathesis works:
  1. It reads /openapi.json from the running app.
  2. It generates many different valid-looking inputs for each endpoint
     (using property-based testing, similar to Hypothesis).
  3. It sends those inputs and checks that every response:
     - Has the documented status code
     - Has a body that matches the documented response schema
     - Does not return a 5xx server error for valid inputs

  This catches bugs that hand-written tests miss: edge cases in validation,
  fields present in the DB but missing from the response model, etc.

Note on schemathesis v4:
  The schema object must be built at module level (outside a fixture) so the
  @schema.parametrize() decorator can register test cases at collection time.
  We use a temporary in-memory database seeded by the fixture for isolation.
"""

import pathlib
import sqlite3
import tempfile

import pytest
import schemathesis
from schemathesis.checks import CHECKS, load_all_checks
from schemathesis.openapi import from_asgi

load_all_checks()
_positive_data_acceptance = CHECKS.get_one("positive_data_acceptance")

from server.database import get_db
from server.main import create_app

# Build a temporary real database so the app has something to work with.
# This is module-scoped: one DB for all contract test cases.
_tmp_dir = tempfile.mkdtemp()
_db_path = pathlib.Path(_tmp_dir) / "contract_test.db"

_migrations_dir = pathlib.Path(__file__).parent.parent.parent.parent / "migrations"
_conn = sqlite3.connect(_db_path)
for _sql_file in sorted(_migrations_dir.glob("*.sql")):
    _conn.executescript(_sql_file.read_text(encoding="utf-8"))
_conn.execute("INSERT INTO concepts VALUES ('python', 'A language', '# Python')")
_conn.execute("INSERT INTO concepts VALUES ('language', 'Communication', '')")
_conn.execute("INSERT INTO relationships (from_id, to_id, type) VALUES ('python', 'language', 'instance')")
_conn.commit()
_conn.close()

_app = create_app(db_path=_db_path)

schema = from_asgi("/openapi.json", _app)


@schema.parametrize()
def test_api_conforms_to_schema(case):
    """
    This single test function expands into one test per endpoint per HTTP method.
    schemathesis generates the inputs; we just check the responses.

    If this test fails, it means the server returned something different from
    what the OpenAPI schema promises — a contract violation that would break
    any client following the documentation.

    Note: positive_data_acceptance is excluded because FastAPI serialises the
    JSON null literal to the string "null" in URL query parameters, which then
    fails enum validation. This is a known FastAPI/schemathesis incompatibility
    for nullable enum query parameters, not a real contract violation.
    """
    case.call_and_validate(excluded_checks=[_positive_data_acceptance])
