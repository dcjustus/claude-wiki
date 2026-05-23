"""
server/routers/concepts.py — HTTP handlers for /concepts endpoints.

Each function here is a route handler: it receives an HTTP request, calls the
repository to read or write the database, and returns an HTTP response. No SQL
is written here — all queries live in repository.py.
"""

from fastapi import APIRouter, Depends, HTTPException, status

import aiosqlite

from server.database import get_db
from server.models import (
    Concept,
    ConceptCreate,
    ConceptPatch,
    ConceptRelationships,
    ConceptSummary,
    ConceptUpdate,
)
from server.repository import ConceptRepository

router = APIRouter(prefix="/concepts", tags=["concepts"])

_400 = {400: {"description": "Bad request (e.g. malformed JSON body)"}}
_404 = {404: {"description": "Concept not found"}}
_409 = {409: {"description": "Concept already exists"}}


def _repo(db: aiosqlite.Connection = Depends(get_db)) -> ConceptRepository:
    return ConceptRepository(db)


@router.get("", response_model=list[ConceptSummary])
async def list_concepts(repo: ConceptRepository = Depends(_repo)):
    """Return all concepts sorted alphabetically, without notes."""
    return await repo.list_concepts()


@router.post("", response_model=Concept, status_code=status.HTTP_201_CREATED, responses={**_400, **_409})
async def create_concept(
    data: ConceptCreate,
    repo: ConceptRepository = Depends(_repo),
):
    """Create a new concept. Returns 409 if the ID is already taken."""
    if await repo.concept_exists(data.id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Concept '{data.id}' already exists",
        )
    return await repo.create_concept(data)


@router.get("/{concept_id}", response_model=Concept, responses={**_404})
async def get_concept(
    concept_id: str,
    repo: ConceptRepository = Depends(_repo),
):
    """Return a single concept including its Markdown notes."""
    concept = await repo.get_concept(concept_id)
    if concept is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Concept '{concept_id}' not found",
        )
    return concept


@router.put("/{concept_id}", response_model=Concept, responses={**_404})
async def update_concept(
    concept_id: str,
    data: ConceptUpdate,
    repo: ConceptRepository = Depends(_repo),
):
    """Replace all mutable fields of a concept. Returns 404 if not found."""
    if not await repo.concept_exists(concept_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Concept '{concept_id}' not found",
        )
    return await repo.update_concept(concept_id, data)


@router.patch("/{concept_id}", response_model=Concept, responses={**_404})
async def patch_concept(
    concept_id: str,
    data: ConceptPatch,
    repo: ConceptRepository = Depends(_repo),
):
    """Update only the supplied fields of a concept. Returns 404 if not found."""
    concept = await repo.patch_concept(concept_id, data)
    if concept is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Concept '{concept_id}' not found",
        )
    return concept


@router.delete("/{concept_id}", status_code=status.HTTP_204_NO_CONTENT, responses={**_404})
async def delete_concept(
    concept_id: str,
    repo: ConceptRepository = Depends(_repo),
):
    """Delete a concept and all its relationships (via ON DELETE CASCADE)."""
    deleted = await repo.delete_concept(concept_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Concept '{concept_id}' not found",
        )


@router.get("/{concept_id}/relationships", response_model=ConceptRelationships, responses={**_404})
async def get_concept_relationships(
    concept_id: str,
    repo: ConceptRepository = Depends(_repo),
):
    """Return all outgoing and incoming relationships for a concept."""
    if not await repo.concept_exists(concept_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Concept '{concept_id}' not found",
        )
    return await repo.get_concept_relationships(concept_id)
