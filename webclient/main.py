"""
webclient/main.py — server-side-rendered web UI for claude-wiki.

This is a small FastAPI application that serves HTML pages using Jinja2
templates. It reads data by calling the REST API (not the database directly),
so it is a proper client in the same way the CLI and TUI are.

Start with:
    uvicorn webclient.main:app --port 8001

Then open http://localhost:8001 in a browser.
The API server must be running at WIKI_SERVER_URL (default http://localhost:8000).
"""

import os
import pathlib

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

BASE_DIR = pathlib.Path(__file__).parent

app = FastAPI(title="claude-wiki web UI")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


def _api_base() -> str:
    return os.environ.get("WIKI_SERVER_URL", "http://localhost:8000")


def _api_client() -> httpx.Client:
    return httpx.Client(base_url=_api_base(), timeout=10.0)


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    """Concept list page."""
    with _api_client() as http:
        resp = http.get("/concepts")
    resp.raise_for_status()
    concepts = resp.json()
    return templates.TemplateResponse(
        "index.html", {"request": request, "concepts": concepts}
    )


@app.get("/concepts/{concept_id}", response_class=HTMLResponse)
def concept_detail(concept_id: str, request: Request):
    """Concept detail page with relationships and notes."""
    with _api_client() as http:
        concept_resp = http.get(f"/concepts/{concept_id}")
        if concept_resp.status_code == 404:
            raise HTTPException(status_code=404, detail=f"Concept '{concept_id}' not found")
        concept_resp.raise_for_status()

        rels_resp = http.get(f"/concepts/{concept_id}/relationships")
        rels_resp.raise_for_status()

    return templates.TemplateResponse(
        "concept.html",
        {
            "request": request,
            "concept": concept_resp.json(),
            "relationships": rels_resp.json(),
        },
    )
