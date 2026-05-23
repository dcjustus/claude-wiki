"""
tests/conftest.py — shared pytest fixtures for all test modules.

Fixtures are functions that set up (and tear down) resources that tests need.
pytest discovers them automatically — any test file can use these by naming
them as parameters.

The key fixtures here follow this dependency chain:

    db  →  repo  (for unit tests that go straight to SQL)
    db  →  app   (for integration tests that go through HTTP)
    app →  client (httpx client bound to the app, no real server needed)

Using an in-memory SQLite database (:memory:) means each test gets a fresh,
empty database. Tests cannot accidentally affect each other's data.
"""

import pathlib

import aiosqlite
import httpx
import pytest
import pytest_asyncio
from httpx import ASGITransport

from server.main import create_app
from server.repository import ConceptRepository

MIGRATIONS_DIR = pathlib.Path(__file__).parent.parent / "migrations"


async def _apply_schema(conn: aiosqlite.Connection) -> None:
    """Run migration SQL files against an open connection."""
    for sql_file in sorted(MIGRATIONS_DIR.glob("*.sql")):
        await conn.executescript(sql_file.read_text(encoding="utf-8"))
    await conn.commit()


@pytest_asyncio.fixture
async def db():
    """
    An in-memory SQLite database with the full schema applied.

    Using ':memory:' means the database exists only while the fixture is alive.
    Every test that uses this fixture starts with a completely empty database,
    so tests cannot interfere with each other.
    """
    conn = await aiosqlite.connect(":memory:")
    conn.row_factory = aiosqlite.Row
    await conn.execute("PRAGMA foreign_keys = ON")
    await _apply_schema(conn)
    try:
        yield conn
    finally:
        await conn.close()


@pytest_asyncio.fixture
async def repo(db):
    """A ConceptRepository backed by the in-memory test database."""
    return ConceptRepository(db)


@pytest_asyncio.fixture
async def client(db):
    """
    An httpx AsyncClient that sends requests directly to the FastAPI app.

    ASGITransport bypasses the network entirely: requests go straight into
    the app's Python code. This is much faster than starting a real server,
    and the test database is injected via dependency override so the app
    never touches wiki.db.

    This is the standard pattern recommended by the FastAPI documentation
    for integration testing.
    """
    app = create_app()
    app.state.db = db

    # Override the get_db dependency so every route gets our test DB.
    from server.database import get_db

    async def _get_test_db():
        yield db

    app.dependency_overrides[get_db] = _get_test_db

    async with httpx.AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as c:
        yield c
