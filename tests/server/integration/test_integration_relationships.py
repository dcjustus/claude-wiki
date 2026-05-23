"""
tests/server/integration/test_integration_relationships.py
Type: INTEGRATION

Integration tests for the /relationships endpoints.
"""

import pytest


async def _seed(client, concepts=("a", "b", "c")):
    for cid in concepts:
        await client.post("/concepts", json={"id": cid, "description": f"Concept {cid}"})


class TestListRelationships:
    async def test_empty(self, client):
        response = await client.get("/relationships")
        assert response.status_code == 200
        assert response.json() == []

    async def test_returns_all(self, client):
        await _seed(client)
        await client.post("/relationships", json={"from_id": "a", "to_id": "b", "type": "broader"})
        await client.post("/relationships", json={"from_id": "b", "to_id": "c", "type": "related"})
        response = await client.get("/relationships")
        assert len(response.json()) == 2

    async def test_filter_by_type(self, client):
        await _seed(client)
        await client.post("/relationships", json={"from_id": "a", "to_id": "b", "type": "broader"})
        await client.post("/relationships", json={"from_id": "b", "to_id": "c", "type": "related"})
        response = await client.get("/relationships?type=broader")
        assert len(response.json()) == 1
        assert response.json()[0]["type"] == "broader"

    async def test_filter_invalid_type_returns_422(self, client):
        response = await client.get("/relationships?type=sibling")
        assert response.status_code == 422


class TestCreateRelationship:
    async def test_creates_and_returns_201(self, client):
        await _seed(client, ("python", "language"))
        response = await client.post(
            "/relationships",
            json={"from_id": "python", "to_id": "language", "type": "instance"},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["from_id"] == "python"
        assert body["to_id"] == "language"
        assert body["type"] == "instance"
        assert isinstance(body["id"], int)

    async def test_missing_from_concept_returns_404(self, client):
        await client.post("/concepts", json={"id": "b", "description": "B"})
        response = await client.post(
            "/relationships", json={"from_id": "missing", "to_id": "b", "type": "related"}
        )
        assert response.status_code == 404

    async def test_missing_to_concept_returns_404(self, client):
        await client.post("/concepts", json={"id": "a", "description": "A"})
        response = await client.post(
            "/relationships", json={"from_id": "a", "to_id": "missing", "type": "related"}
        )
        assert response.status_code == 404

    async def test_duplicate_relationship_returns_409(self, client):
        await _seed(client, ("a", "b"))
        payload = {"from_id": "a", "to_id": "b", "type": "related"}
        await client.post("/relationships", json=payload)
        response = await client.post("/relationships", json=payload)
        assert response.status_code == 409

    async def test_invalid_type_returns_422(self, client):
        await _seed(client, ("a", "b"))
        response = await client.post(
            "/relationships", json={"from_id": "a", "to_id": "b", "type": "sibling"}
        )
        assert response.status_code == 422

    async def test_all_valid_types_accepted(self, client):
        concepts = [f"c{i}" for i in range(10)]
        await _seed(client, concepts)
        types = ["broader", "narrower", "related", "type", "instance"]
        for i, rel_type in enumerate(types):
            response = await client.post(
                "/relationships",
                json={"from_id": concepts[i], "to_id": concepts[i + 1], "type": rel_type},
            )
            assert response.status_code == 201


class TestDeleteRelationship:
    async def test_delete_returns_204(self, client):
        await _seed(client, ("a", "b"))
        create_resp = await client.post(
            "/relationships", json={"from_id": "a", "to_id": "b", "type": "related"}
        )
        rel_id = create_resp.json()["id"]
        response = await client.delete(f"/relationships/{rel_id}")
        assert response.status_code == 204

    async def test_deleted_relationship_not_in_list(self, client):
        await _seed(client, ("a", "b"))
        create_resp = await client.post(
            "/relationships", json={"from_id": "a", "to_id": "b", "type": "related"}
        )
        rel_id = create_resp.json()["id"]
        await client.delete(f"/relationships/{rel_id}")
        assert await client.get("/relationships") and (await client.get("/relationships")).json() == []

    async def test_delete_missing_returns_404(self, client):
        response = await client.delete("/relationships/99999")
        assert response.status_code == 404
