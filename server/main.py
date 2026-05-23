"""
server/main.py — FastAPI application factory for the claude-wiki REST API.

Start the server with:
    uv run uvicorn server.main:app --reload

Then open http://localhost:8000/docs in a browser for the interactive API
explorer (generated automatically from the Pydantic models in models.py).
"""

import os
import pathlib

from fastapi import FastAPI

from server.database import make_lifespan
from server.routers import concepts, relationships


def create_app(db_path: pathlib.Path | None = None) -> FastAPI:
    """
    Build and return the FastAPI application.

    Accepting db_path as a parameter (instead of hardcoding it) lets tests
    inject an in-memory or temporary database without touching the real wiki.db.
    """
    lifespan = make_lifespan(db_path) if db_path else make_lifespan()

    application = FastAPI(
        title="claude-wiki API",
        description=(
            "REST API for the claude-wiki concept-graph knowledge base. "
            "All clients (TUI, web, CLI) read and write data through this API."
        ),
        version="0.1.0",
        lifespan=lifespan,
    )

    application.include_router(concepts.router)
    application.include_router(relationships.router)

    @application.get("/health", tags=["utility"])
    async def health():
        """Liveness check — returns 200 OK when the server is running."""
        return {"status": "ok"}

    return application


def _db_path_from_env() -> pathlib.Path | None:
    """Read WIKI_DB env var; return None to use the built-in default."""
    val = os.environ.get("WIKI_DB")
    return pathlib.Path(val) if val else None


app = create_app(db_path=_db_path_from_env())
