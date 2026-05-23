"""
tests/server/unit/test_unit_models.py
Type: UNIT

These tests verify that the Pydantic models in server/models.py validate data
correctly. They test one class at a time with no database or network involved.

Why test models separately?
  The models define the API contract. If a model silently accepts bad data,
  clients will receive unexpected responses. Catching validation bugs here,
  before any HTTP machinery is involved, gives very precise error messages.
"""

import pytest
from pydantic import ValidationError

from server.models import (
    Concept,
    ConceptCreate,
    ConceptPatch,
    ConceptRelationships,
    ConceptUpdate,
    Relationship,
    RelationshipCreate,
    RelationshipType,
)


# ---------------------------------------------------------------------------
# ConceptCreate validation
# ---------------------------------------------------------------------------

class TestConceptCreate:
    def test_valid_slug(self):
        c = ConceptCreate(id="machine-learning", description="A subfield of AI")
        assert c.id == "machine-learning"

    def test_slug_with_numbers(self):
        ConceptCreate(id="web2", description="Second generation web")

    def test_rejects_uppercase(self):
        with pytest.raises(ValidationError):
            ConceptCreate(id="MachineLearning", description="Bad slug")

    def test_rejects_spaces(self):
        with pytest.raises(ValidationError):
            ConceptCreate(id="machine learning", description="Bad slug")

    def test_rejects_leading_hyphen(self):
        with pytest.raises(ValidationError):
            ConceptCreate(id="-bad", description="Bad slug")

    def test_rejects_leading_digit(self):
        with pytest.raises(ValidationError):
            ConceptCreate(id="1bad", description="Bad slug")

    def test_rejects_empty_description(self):
        with pytest.raises(ValidationError):
            ConceptCreate(id="good-slug", description="")

    def test_rejects_description_over_500_chars(self):
        with pytest.raises(ValidationError):
            ConceptCreate(id="good-slug", description="x" * 501)

    def test_notes_defaults_to_empty(self):
        c = ConceptCreate(id="foo", description="A thing")
        assert c.notes == ""

    def test_notes_can_be_set(self):
        c = ConceptCreate(id="foo", description="A thing", notes="# Heading\nBody text")
        assert c.notes.startswith("# Heading")


# ---------------------------------------------------------------------------
# ConceptPatch — all fields optional
# ---------------------------------------------------------------------------

class TestConceptPatch:
    def test_empty_patch_is_valid(self):
        p = ConceptPatch()
        assert p.description is None
        assert p.notes is None

    def test_partial_patch_description_only(self):
        p = ConceptPatch(description="Updated")
        assert p.description == "Updated"
        assert p.notes is None

    def test_partial_patch_notes_only(self):
        p = ConceptPatch(notes="New notes")
        assert p.notes == "New notes"
        assert p.description is None


# ---------------------------------------------------------------------------
# RelationshipType enum
# ---------------------------------------------------------------------------

class TestRelationshipType:
    def test_all_valid_types(self):
        for t in ("broader", "narrower", "related", "type", "instance"):
            rt = RelationshipType(t)
            assert rt.value == t

    def test_rejects_unknown_type(self):
        with pytest.raises(ValueError):
            RelationshipType("sibling")

    def test_is_string_subclass(self):
        assert isinstance(RelationshipType.broader, str)


# ---------------------------------------------------------------------------
# RelationshipCreate
# ---------------------------------------------------------------------------

class TestRelationshipCreate:
    def test_valid(self):
        r = RelationshipCreate(from_id="python", to_id="language", type=RelationshipType.instance)
        assert r.type == RelationshipType.instance

    def test_type_from_string(self):
        r = RelationshipCreate(from_id="a", to_id="b", type="broader")
        assert r.type == RelationshipType.broader

    def test_rejects_invalid_type(self):
        with pytest.raises(ValidationError):
            RelationshipCreate(from_id="a", to_id="b", type="sibling")


# ---------------------------------------------------------------------------
# ConceptRelationships structure
# ---------------------------------------------------------------------------

class TestConceptRelationships:
    def test_empty_relationships(self):
        cr = ConceptRelationships(concept_id="python", outgoing=[], incoming=[])
        assert cr.outgoing == []
        assert cr.incoming == []

    def test_with_relationships(self):
        rel = Relationship(id=1, from_id="python", to_id="language", type=RelationshipType.instance)
        cr = ConceptRelationships(concept_id="python", outgoing=[rel], incoming=[])
        assert len(cr.outgoing) == 1
        assert cr.outgoing[0].to_id == "language"
