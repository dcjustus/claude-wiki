"""
server/routers/relationships.py — HTTP handlers for /relationships endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

import aiosqlite

from server.database import get_db
from server.models import Relationship, RelationshipCreate, RelationshipType
from server.repository import ConceptRepository

router = APIRouter(prefix="/relationships", tags=["relationships"])

_400 = {400: {"description": "Bad request (e.g. malformed JSON body)"}}
_404 = {404: {"description": "Relationship or concept not found"}}
_409 = {409: {"description": "Relationship already exists"}}


def _repo(db: aiosqlite.Connection = Depends(get_db)) -> ConceptRepository:
    return ConceptRepository(db)


@router.get("", response_model=list[Relationship], responses={**_400})
async def list_relationships(
    type: RelationshipType | None = Query(None, description="Filter by relationship type"),
    repo: ConceptRepository = Depends(_repo),
):
    """Return all relationships, optionally filtered by type."""
    return await repo.list_relationships(rel_type=type.value if type else None)


@router.post("", response_model=Relationship, status_code=status.HTTP_201_CREATED, responses={**_400, **_404, **_409})
async def create_relationship(
    data: RelationshipCreate,
    repo: ConceptRepository = Depends(_repo),
):
    """
    Create a directed relationship between two concepts.
    Returns 404 if either concept does not exist.
    Returns 409 if the identical relationship already exists.
    """
    if not await repo.concept_exists(data.from_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Concept '{data.from_id}' not found",
        )
    if not await repo.concept_exists(data.to_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Concept '{data.to_id}' not found",
        )
    if await repo.relationship_exists(data.from_id, data.to_id, data.type.value):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Relationship already exists",
        )
    return await repo.create_relationship(data)


@router.delete("/{rel_id}", status_code=status.HTTP_204_NO_CONTENT, responses={**_404})
async def delete_relationship(
    rel_id: int = Path(ge=1, le=9223372036854775807),
    repo: ConceptRepository = Depends(_repo),
):
    """Delete a relationship by its numeric ID."""
    deleted = await repo.delete_relationship(rel_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Relationship {rel_id} not found",
        )
