"""
server/repository.py — all SQL queries for the claude-wiki API.

The repository pattern keeps every SQL statement in one place. Routers call
repository methods and never write SQL themselves. This makes it easy to:
  - Unit-test queries without starting an HTTP server.
  - Swap the database engine later without touching route handlers.
  - Read all data-access logic in one file.

All methods are async because they use aiosqlite.
"""

import aiosqlite

from server.models import (
    Concept,
    ConceptCreate,
    ConceptPatch,
    ConceptRelationships,
    ConceptSummary,
    ConceptUpdate,
    Relationship,
    RelationshipCreate,
    RelationshipType,
)


class ConceptRepository:
    def __init__(self, db: aiosqlite.Connection) -> None:
        self.db = db

    # ------------------------------------------------------------------
    # Concepts
    # ------------------------------------------------------------------

    async def list_concepts(self) -> list[ConceptSummary]:
        async with self.db.execute(
            "SELECT id, description FROM concepts ORDER BY id"
        ) as cursor:
            rows = await cursor.fetchall()
        return [ConceptSummary(id=r["id"], description=r["description"]) for r in rows]

    async def get_concept(self, concept_id: str) -> Concept | None:
        async with self.db.execute(
            "SELECT id, description, notes FROM concepts WHERE id = ?", (concept_id,)
        ) as cursor:
            row = await cursor.fetchone()
        if row is None:
            return None
        return Concept(id=row["id"], description=row["description"], notes=row["notes"])

    async def create_concept(self, data: ConceptCreate) -> Concept:
        await self.db.execute(
            "INSERT INTO concepts (id, description, notes) VALUES (?, ?, ?)",
            (data.id, data.description, data.notes),
        )
        await self.db.commit()
        return Concept(id=data.id, description=data.description, notes=data.notes)

    async def update_concept(self, concept_id: str, data: ConceptUpdate) -> Concept | None:
        await self.db.execute(
            "UPDATE concepts SET description = ?, notes = ? WHERE id = ?",
            (data.description, data.notes, concept_id),
        )
        await self.db.commit()
        return await self.get_concept(concept_id)

    async def patch_concept(self, concept_id: str, data: ConceptPatch) -> Concept | None:
        existing = await self.get_concept(concept_id)
        if existing is None:
            return None
        description = data.description if data.description is not None else existing.description
        notes = data.notes if data.notes is not None else existing.notes
        await self.db.execute(
            "UPDATE concepts SET description = ?, notes = ? WHERE id = ?",
            (description, notes, concept_id),
        )
        await self.db.commit()
        return await self.get_concept(concept_id)

    async def delete_concept(self, concept_id: str) -> bool:
        async with self.db.execute(
            "DELETE FROM concepts WHERE id = ?", (concept_id,)
        ) as cursor:
            deleted = cursor.rowcount > 0
        await self.db.commit()
        return deleted

    async def concept_exists(self, concept_id: str) -> bool:
        async with self.db.execute(
            "SELECT 1 FROM concepts WHERE id = ?", (concept_id,)
        ) as cursor:
            return await cursor.fetchone() is not None

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------

    def _row_to_relationship(self, row: aiosqlite.Row) -> Relationship:
        return Relationship(
            id=row["id"],
            from_id=row["from_id"],
            to_id=row["to_id"],
            type=RelationshipType(row["type"]),
        )

    async def list_relationships(
        self, rel_type: str | None = None
    ) -> list[Relationship]:
        if rel_type is not None:
            async with self.db.execute(
                "SELECT id, from_id, to_id, type FROM relationships WHERE type = ? ORDER BY id",
                (rel_type,),
            ) as cursor:
                rows = await cursor.fetchall()
        else:
            async with self.db.execute(
                "SELECT id, from_id, to_id, type FROM relationships ORDER BY id"
            ) as cursor:
                rows = await cursor.fetchall()
        return [self._row_to_relationship(r) for r in rows]

    async def get_concept_relationships(self, concept_id: str) -> ConceptRelationships:
        async with self.db.execute(
            "SELECT id, from_id, to_id, type FROM relationships WHERE from_id = ? ORDER BY type, to_id",
            (concept_id,),
        ) as cursor:
            outgoing_rows = await cursor.fetchall()

        async with self.db.execute(
            "SELECT id, from_id, to_id, type FROM relationships WHERE to_id = ? ORDER BY type, from_id",
            (concept_id,),
        ) as cursor:
            incoming_rows = await cursor.fetchall()

        return ConceptRelationships(
            concept_id=concept_id,
            outgoing=[self._row_to_relationship(r) for r in outgoing_rows],
            incoming=[self._row_to_relationship(r) for r in incoming_rows],
        )

    async def create_relationship(self, data: RelationshipCreate) -> Relationship:
        async with self.db.execute(
            "INSERT INTO relationships (from_id, to_id, type) VALUES (?, ?, ?)",
            (data.from_id, data.to_id, data.type.value),
        ) as cursor:
            rel_id = cursor.lastrowid
        await self.db.commit()
        return Relationship(
            id=rel_id,
            from_id=data.from_id,
            to_id=data.to_id,
            type=data.type,
        )

    async def delete_relationship(self, rel_id: int) -> bool:
        async with self.db.execute(
            "DELETE FROM relationships WHERE id = ?", (rel_id,)
        ) as cursor:
            deleted = cursor.rowcount > 0
        await self.db.commit()
        return deleted

    async def relationship_exists(self, from_id: str, to_id: str, rel_type: str) -> bool:
        async with self.db.execute(
            "SELECT 1 FROM relationships WHERE from_id = ? AND to_id = ? AND type = ?",
            (from_id, to_id, rel_type),
        ) as cursor:
            return await cursor.fetchone() is not None
