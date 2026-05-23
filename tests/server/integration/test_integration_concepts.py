"""
tests/server/integration/test_integration_concepts.py
Type: INTEGRATION

These tests send real HTTP requests through the FastAPI application to a real
(in-memory) SQLite database. They verify that the HTTP layer, the repository,
and the database all work together correctly.

The `client` fixture in conftest.py provides an httpx.AsyncClient that uses
ASGITransport — requests go straight into FastAPI's Python code without any
real network or TCP connections.

Integration tests are slower than unit tests (they do more work) but they
catch bugs that unit tests cannot: wrong HTTP status codes, missing fields in
response bodies, serialisation errors, and incorrect route behaviour.
"""

import pytest


class TestListConcepts:
    async def test_empty_database_returns_empty_list(self, client):
        response = await client.get("/concepts")
        assert response.status_code == 200
        assert response.json() == []

    async def test_returns_all_concepts_sorted(self, client):
        await client.post("/concepts", json={"id": "zebra", "description": "A striped animal"})
        await client.post("/concepts", json={"id": "aardvark", "description": "A burrowing mammal"})
        response = await client.get("/concepts")
        ids = [c["id"] for c in response.json()]
        assert ids == ["aardvark", "zebra"]

    async def test_list_does_not_include_notes(self, client):
        await client.post("/concepts", json={"id": "foo", "description": "A thing", "notes": "Secret"})
        response = await client.get("/concepts")
        concept = response.json()[0]
        assert "notes" not in concept


class TestCreateConcept:
    async def test_creates_and_returns_201(self, client):
        response = await client.post(
            "/concepts",
            json={"id": "algorithm", "description": "A step-by-step procedure"},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["id"] == "algorithm"
        assert body["notes"] == ""

    async def test_duplicate_id_returns_409(self, client):
        await client.post("/concepts", json={"id": "foo", "description": "First"})
        response = await client.post("/concepts", json={"id": "foo", "description": "Second"})
        assert response.status_code == 409

    async def test_invalid_slug_returns_422(self, client):
        response = await client.post("/concepts", json={"id": "Bad Slug!", "description": "X"})
        assert response.status_code == 422

    async def test_empty_description_returns_422(self, client):
        response = await client.post("/concepts", json={"id": "good", "description": ""})
        assert response.status_code == 422

    async def test_notes_are_stored(self, client):
        await client.post("/concepts", json={"id": "foo", "description": "A thing", "notes": "# Notes"})
        response = await client.get("/concepts/foo")
        assert response.json()["notes"] == "# Notes"


class TestGetConcept:
    async def test_returns_full_concept(self, client):
        await client.post("/concepts", json={"id": "python", "description": "A language", "notes": "Guido"})
        response = await client.get("/concepts/python")
        assert response.status_code == 200
        body = response.json()
        assert body["id"] == "python"
        assert body["description"] == "A language"
        assert body["notes"] == "Guido"

    async def test_missing_concept_returns_404(self, client):
        response = await client.get("/concepts/does-not-exist")
        assert response.status_code == 404
        assert "does-not-exist" in response.json()["detail"]


class TestUpdateConcept:
    async def test_put_replaces_fields(self, client):
        await client.post("/concepts", json={"id": "foo", "description": "Old", "notes": "Old notes"})
        response = await client.put("/concepts/foo", json={"description": "New", "notes": "New notes"})
        assert response.status_code == 200
        body = response.json()
        assert body["description"] == "New"
        assert body["notes"] == "New notes"

    async def test_put_missing_returns_404(self, client):
        response = await client.put("/concepts/missing", json={"description": "X"})
        assert response.status_code == 404

    async def test_patch_updates_only_description(self, client):
        await client.post("/concepts", json={"id": "foo", "description": "Old", "notes": "Keep"})
        response = await client.patch("/concepts/foo", json={"description": "New"})
        assert response.status_code == 200
        body = response.json()
        assert body["description"] == "New"
        assert body["notes"] == "Keep"

    async def test_patch_missing_returns_404(self, client):
        response = await client.patch("/concepts/missing", json={"description": "X"})
        assert response.status_code == 404


class TestDeleteConcept:
    async def test_delete_returns_204(self, client):
        await client.post("/concepts", json={"id": "foo", "description": "X"})
        response = await client.delete("/concepts/foo")
        assert response.status_code == 204

    async def test_deleted_concept_is_gone(self, client):
        await client.post("/concepts", json={"id": "foo", "description": "X"})
        await client.delete("/concepts/foo")
        response = await client.get("/concepts/foo")
        assert response.status_code == 404

    async def test_delete_missing_returns_404(self, client):
        response = await client.delete("/concepts/missing")
        assert response.status_code == 404

    async def test_delete_cascades_relationships(self, client):
        await client.post("/concepts", json={"id": "a", "description": "A"})
        await client.post("/concepts", json={"id": "b", "description": "B"})
        await client.post("/relationships", json={"from_id": "a", "to_id": "b", "type": "related"})
        await client.delete("/concepts/a")
        response = await client.get("/relationships")
        assert response.json() == []


class TestConceptRelationships:
    async def test_returns_outgoing_and_incoming(self, client):
        await client.post("/concepts", json={"id": "python", "description": "A language"})
        await client.post("/concepts", json={"id": "language", "description": "Communication system"})
        await client.post("/concepts", json={"id": "oop", "description": "Paradigm"})
        await client.post("/relationships", json={"from_id": "python", "to_id": "language", "type": "instance"})
        await client.post("/relationships", json={"from_id": "oop", "to_id": "python", "type": "related"})

        response = await client.get("/concepts/python/relationships")
        assert response.status_code == 200
        body = response.json()
        assert body["concept_id"] == "python"
        assert len(body["outgoing"]) == 1
        assert body["outgoing"][0]["to_id"] == "language"
        assert len(body["incoming"]) == 1
        assert body["incoming"][0]["from_id"] == "oop"

    async def test_missing_concept_returns_404(self, client):
        response = await client.get("/concepts/missing/relationships")
        assert response.status_code == 404
