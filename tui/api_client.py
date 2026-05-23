"""
tui/api_client.py — HTTP client for the claude-wiki REST API.

This module is a thin wrapper around httpx.AsyncClient. The TUI imports this
instead of touching the database directly.

Why a wrapper instead of calling httpx directly in the app?
  - It makes the TUI unit-testable: tests can inject a fake transport (see
    tests/tui/unit/test_unit_api_client.py) without starting a real server.
  - It puts all URL construction in one place, so route changes only need
    one edit.
  - It converts raw JSON dicts into typed Pydantic models, so the app code
    never deals with untyped dictionaries.
"""

import httpx

from server.models import Concept, ConceptRelationships, ConceptSummary


class WikiApiClient:
    def __init__(self, http: httpx.AsyncClient) -> None:
        self._http = http

    async def list_concepts(self) -> list[ConceptSummary]:
        resp = await self._http.get("/concepts")
        resp.raise_for_status()
        return [ConceptSummary(**item) for item in resp.json()]

    async def sorted_names(self) -> list[str]:
        concepts = await self.list_concepts()
        return sorted(c.id for c in concepts)

    async def get_concept(self, concept_id: str) -> Concept | None:
        resp = await self._http.get(f"/concepts/{concept_id}")
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return Concept(**resp.json())

    async def get_relationships(self, concept_id: str) -> ConceptRelationships | None:
        resp = await self._http.get(f"/concepts/{concept_id}/relationships")
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return ConceptRelationships(**resp.json())
