"""
server/models.py — Pydantic data models for the claude-wiki REST API.

These models do three things at once:
  1. Validate incoming request bodies (FastAPI rejects bad input automatically).
  2. Shape outgoing response bodies (FastAPI serialises these to JSON).
  3. Define the API contract — the OpenAPI schema at /openapi.json is generated
     directly from these classes, so contract tests always stay in sync.

Every client (TUI, CLI, web) should deserialise API responses into matching
structures. If a field changes here, all clients need to be updated too.
"""

from enum import Enum

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Relationship type vocabulary
# ---------------------------------------------------------------------------

class RelationshipType(str, Enum):
    """The five allowed relationship types between concepts."""
    broader = "broader"
    narrower = "narrower"
    related = "related"
    type = "type"
    instance = "instance"


# ---------------------------------------------------------------------------
# Concept models
# ---------------------------------------------------------------------------

class ConceptSummary(BaseModel):
    """A concept without its notes — used in list responses to keep payloads small."""
    id: str
    description: str


class Concept(BaseModel):
    """A full concept including extended Markdown notes."""
    id: str
    description: str
    notes: str


class ConceptCreate(BaseModel):
    """Request body for POST /concepts."""
    id: str = Field(
        pattern=r"^[a-z][a-z0-9-]*$",
        description="Lowercase hyphen-separated slug, e.g. 'machine-learning'",
    )
    description: str = Field(min_length=1, max_length=500)
    notes: str = ""


class ConceptUpdate(BaseModel):
    """Request body for PUT /concepts/{id} — replaces all mutable fields."""
    description: str = Field(min_length=1, max_length=500)
    notes: str = ""


class ConceptPatch(BaseModel):
    """Request body for PATCH /concepts/{id} — updates only the supplied fields."""
    description: str | None = None
    notes: str | None = None


# ---------------------------------------------------------------------------
# Relationship models
# ---------------------------------------------------------------------------

class Relationship(BaseModel):
    """A directed edge between two concepts, as returned by the API."""
    id: int
    from_id: str
    to_id: str
    type: RelationshipType


class RelationshipCreate(BaseModel):
    """Request body for POST /relationships."""
    from_id: str
    to_id: str
    type: RelationshipType


class ConceptRelationships(BaseModel):
    """All relationships touching a single concept, split by direction."""
    concept_id: str
    outgoing: list[Relationship]
    incoming: list[Relationship]
