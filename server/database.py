"""
server/database.py — SQLite connection management for the FastAPI server.

The connection is opened once when the server starts (via the lifespan context
manager) and closed when the server shuts down. Route handlers receive it via
FastAPI's dependency injection system (Depends).

Why aiosqlite?
  FastAPI runs on an async event loop. A regular sqlite3 call blocks the entire
  event loop while waiting for the disk. aiosqlite runs SQLite in a background
  thread and exposes an async interface, so the event loop can handle other
  requests while a query runs.
"""

import pathlib
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import aiosqlite
from fastapi import FastAPI, Request

ROOT = pathlib.Path(__file__).parent.parent
DEFAULT_DB = ROOT / "wiki.db"


def make_lifespan(db_path: pathlib.Path = DEFAULT_DB):
    """
    Return a FastAPI lifespan context manager that opens and closes the DB.

    Storing the connection on app.state lets every request handler reach it
    through the `get_db` dependency below without any global variables.
    """
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        conn = await aiosqlite.connect(db_path)
        conn.row_factory = aiosqlite.Row
        await conn.execute("PRAGMA foreign_keys = ON")
        app.state.db = conn
        try:
            yield
        finally:
            await conn.close()

    return lifespan


async def get_db(request: Request) -> AsyncGenerator[aiosqlite.Connection, None]:
    """FastAPI dependency: yield the open database connection for one request."""
    yield request.app.state.db
