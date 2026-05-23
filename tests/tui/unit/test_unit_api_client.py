"""
tests/tui/unit/test_unit_api_client.py
Type: UNIT

These tests verify tui/api_client.py — the thin wrapper around httpx that the
TUI uses to talk to the REST API.

Why mock the HTTP responses here?
  The TUI unit tests should not need a running server. Instead, we tell httpx
  to return pre-crafted responses (using httpx.MockTransport). This isolates
  the api_client code completely: if a test fails, the bug is in the client,
  not in the server.

  Integration tests (in tests/server/integration/) are responsible for
  verifying that the server actually behaves as documented.
"""

import json

import httpx
import pytest

from tui.api_client import WikiApiClient


def _mock_client(responses: dict) -> WikiApiClient:
    """
    Build a WikiApiClient backed by a mock transport.

    `responses` maps URL paths to (status_code, json_body) tuples.
    """
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path in responses:
            status, body = responses[path]
            return httpx.Response(status, json=body)
        return httpx.Response(404, json={"detail": "not found"})

    transport = httpx.MockTransport(handler)
    raw_client = httpx.AsyncClient(transport=transport, base_url="http://test")
    return WikiApiClient(raw_client)


class TestListConcepts:
    async def test_returns_list_of_summaries(self):
        api = _mock_client({
            "/concepts": (200, [
                {"id": "python", "description": "A language"},
                {"id": "java", "description": "Another language"},
            ])
        })
        concepts = await api.list_concepts()
        assert len(concepts) == 2
        assert concepts[0].id == "python"

    async def test_empty_list(self):
        api = _mock_client({"/concepts": (200, [])})
        assert await api.list_concepts() == []


class TestGetConcept:
    async def test_returns_concept(self):
        api = _mock_client({
            "/concepts/python": (200, {"id": "python", "description": "A lang", "notes": "# Notes"})
        })
        concept = await api.get_concept("python")
        assert concept is not None
        assert concept.id == "python"
        assert concept.notes == "# Notes"

    async def test_missing_returns_none(self):
        api = _mock_client({})
        concept = await api.get_concept("missing")
        assert concept is None


class TestGetRelationships:
    async def test_returns_concept_relationships(self):
        api = _mock_client({
            "/concepts/python/relationships": (200, {
                "concept_id": "python",
                "outgoing": [{"id": 1, "from_id": "python", "to_id": "language", "type": "instance"}],
                "incoming": [],
            })
        })
        rels = await api.get_relationships("python")
        assert rels is not None
        assert len(rels.outgoing) == 1
        assert rels.outgoing[0].to_id == "language"

    async def test_missing_concept_returns_none(self):
        api = _mock_client({})
        rels = await api.get_relationships("missing")
        assert rels is None


class TestSortedNames:
    async def test_returns_sorted_ids(self):
        api = _mock_client({
            "/concepts": (200, [
                {"id": "python", "description": ""},
                {"id": "java", "description": ""},
            ])
        })
        names = await api.sorted_names()
        assert names == ["java", "python"]
