"""
tests/server/unit/test_unit_repository.py
Type: UNIT

These tests verify the SQL queries in server/repository.py. They use a real
in-memory SQLite database (from the `repo` fixture in conftest.py) but no
HTTP server. This is "unit" testing because we're isolating the data-access
layer from the HTTP layer.

Why use a real database instead of mocking?
  Mocking the database would mean testing fake SQL, not real SQL. Bugs in
  query logic (wrong column names, missing WHERE clauses, bad JOINs) would
  be invisible. Using a real :memory: SQLite database catches those bugs while
  keeping tests fast (no disk I/O) and isolated (empty DB per test).
"""

import pytest

from server.models import (
    ConceptCreate,
    ConceptPatch,
    ConceptUpdate,
    RelationshipCreate,
    RelationshipType,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _add_concept(repo, id="python", description="A language", notes=""):
    return await repo.create_concept(ConceptCreate(id=id, description=description, notes=notes))


async def _add_relationship(repo, from_id, to_id, type_="related"):
    return await repo.create_relationship(
        RelationshipCreate(from_id=from_id, to_id=to_id, type=RelationshipType(type_))
    )


# ---------------------------------------------------------------------------
# Concepts — basic CRUD
# ---------------------------------------------------------------------------

class TestConceptCRUD:
    async def test_create_and_get(self, repo):
        await _add_concept(repo, id="algorithm", description="Step-by-step procedure")
        result = await repo.get_concept("algorithm")
        assert result is not None
        assert result.id == "algorithm"
        assert result.description == "Step-by-step procedure"

    async def test_get_missing_returns_none(self, repo):
        result = await repo.get_concept("does-not-exist")
        assert result is None

    async def test_list_empty(self, repo):
        assert await repo.list_concepts() == []

    async def test_list_sorted_alphabetically(self, repo):
        await _add_concept(repo, id="zebra")
        await _add_concept(repo, id="aardvark")
        await _add_concept(repo, id="mongoose")
        names = [c.id for c in await repo.list_concepts()]
        assert names == ["aardvark", "mongoose", "zebra"]

    async def test_list_does_not_include_notes(self, repo):
        await _add_concept(repo, id="foo", notes="secret notes")
        items = await repo.list_concepts()
        assert not hasattr(items[0], "notes") or not items[0].model_fields.get("notes")

    async def test_update_replaces_fields(self, repo):
        await _add_concept(repo, id="foo", description="Original")
        updated = await repo.update_concept("foo", ConceptUpdate(description="Updated", notes="New notes"))
        assert updated.description == "Updated"
        assert updated.notes == "New notes"

    async def test_update_missing_returns_none(self, repo):
        result = await repo.update_concept("missing", ConceptUpdate(description="X"))
        assert result is None

    async def test_patch_description_only(self, repo):
        await _add_concept(repo, id="foo", description="Old", notes="Keep me")
        patched = await repo.patch_concept("foo", ConceptPatch(description="New"))
        assert patched.description == "New"
        assert patched.notes == "Keep me"

    async def test_patch_notes_only(self, repo):
        await _add_concept(repo, id="foo", description="Keep me", notes="Old notes")
        patched = await repo.patch_concept("foo", ConceptPatch(notes="New notes"))
        assert patched.description == "Keep me"
        assert patched.notes == "New notes"

    async def test_patch_missing_returns_none(self, repo):
        result = await repo.patch_concept("missing", ConceptPatch(description="X"))
        assert result is None

    async def test_delete_existing(self, repo):
        await _add_concept(repo, id="foo")
        deleted = await repo.delete_concept("foo")
        assert deleted is True
        assert await repo.get_concept("foo") is None

    async def test_delete_missing_returns_false(self, repo):
        assert await repo.delete_concept("missing") is False

    async def test_concept_exists(self, repo):
        await _add_concept(repo, id="foo")
        assert await repo.concept_exists("foo") is True
        assert await repo.concept_exists("bar") is False

    async def test_notes_are_stored_and_retrieved(self, repo):
        notes = "# Python\n\nCreated by Guido van Rossum."
        await _add_concept(repo, id="python", notes=notes)
        result = await repo.get_concept("python")
        assert result.notes == notes


# ---------------------------------------------------------------------------
# Relationships
# ---------------------------------------------------------------------------

class TestRelationshipCRUD:
    async def test_create_relationship(self, repo):
        await _add_concept(repo, id="python")
        await _add_concept(repo, id="language")
        rel = await _add_relationship(repo, "python", "language", "instance")
        assert rel.id is not None
        assert rel.from_id == "python"
        assert rel.to_id == "language"
        assert rel.type == RelationshipType.instance

    async def test_list_all_relationships(self, repo):
        await _add_concept(repo, id="a")
        await _add_concept(repo, id="b")
        await _add_concept(repo, id="c")
        await _add_relationship(repo, "a", "b", "broader")
        await _add_relationship(repo, "b", "c", "related")
        rels = await repo.list_relationships()
        assert len(rels) == 2

    async def test_list_filtered_by_type(self, repo):
        await _add_concept(repo, id="a")
        await _add_concept(repo, id="b")
        await _add_concept(repo, id="c")
        await _add_relationship(repo, "a", "b", "broader")
        await _add_relationship(repo, "b", "c", "related")
        broader = await repo.list_relationships(rel_type="broader")
        assert len(broader) == 1
        assert broader[0].type == RelationshipType.broader

    async def test_get_concept_relationships_outgoing_and_incoming(self, repo):
        await _add_concept(repo, id="python")
        await _add_concept(repo, id="language")
        await _add_concept(repo, id="oop")
        await _add_relationship(repo, "python", "language", "instance")
        await _add_relationship(repo, "oop", "python", "related")

        cr = await repo.get_concept_relationships("python")
        assert cr.concept_id == "python"
        assert len(cr.outgoing) == 1
        assert cr.outgoing[0].to_id == "language"
        assert len(cr.incoming) == 1
        assert cr.incoming[0].from_id == "oop"

    async def test_delete_relationship(self, repo):
        await _add_concept(repo, id="a")
        await _add_concept(repo, id="b")
        rel = await _add_relationship(repo, "a", "b")
        deleted = await repo.delete_relationship(rel.id)
        assert deleted is True
        rels = await repo.list_relationships()
        assert rels == []

    async def test_delete_missing_relationship_returns_false(self, repo):
        assert await repo.delete_relationship(999) is False

    async def test_relationship_exists(self, repo):
        await _add_concept(repo, id="a")
        await _add_concept(repo, id="b")
        await _add_relationship(repo, "a", "b", "related")
        assert await repo.relationship_exists("a", "b", "related") is True
        assert await repo.relationship_exists("a", "b", "broader") is False
        assert await repo.relationship_exists("b", "a", "related") is False

    async def test_delete_concept_cascades_relationships(self, repo):
        await _add_concept(repo, id="a")
        await _add_concept(repo, id="b")
        await _add_relationship(repo, "a", "b", "related")
        await repo.delete_concept("a")
        rels = await repo.list_relationships()
        assert rels == []
