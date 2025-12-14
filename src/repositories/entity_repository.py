"""Entity repository for database operations"""

from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import uuid

from src.infrastructure.db_models import EntityModel, RelationshipModel
from src.repositories.base_repository import BaseRepository
from src.models.entity import Entity, EntityType, Relationship, RelationshipType, TextPosition


class EntityRepository(BaseRepository[EntityModel]):
    """Repository for entity operations"""
    
    def __init__(self, session: AsyncSession):
        super().__init__(EntityModel, session)
    
    async def get_by_entity_id(self, entity_id: str) -> Optional[EntityModel]:
        """Get entity by entity_id"""
        return await self.get_by_id(entity_id, "entity_id")
    
    async def get_by_document_id(self, document_id: str) -> List[EntityModel]:
        """Get all entities for a document"""
        stmt = select(self.model).where(self.model.document_id == document_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def get_by_type(
        self,
        entity_type: EntityType,
        document_id: Optional[str] = None
    ) -> List[EntityModel]:
        """Get entities by type, optionally filtered by document"""
        stmt = select(self.model).where(self.model.entity_type == entity_type)
        if document_id:
            stmt = stmt.where(self.model.document_id == document_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def store_entity(self, entity: Entity) -> EntityModel:
        """
        Store entity in database.
        
        Args:
            entity: Entity to store
        
        Returns:
            Stored entity model
        """
        entity_model = EntityModel(
            entity_id=entity.entity_id,
            document_id=entity.document_id,
            entity_type=entity.entity_type,
            value=entity.value,
            normalized_value=entity.normalized_value,
            confidence=entity.confidence,
            position_start=entity.position.start if entity.position else None,
            position_end=entity.position.end if entity.position else None,
            position_page=entity.position.page if entity.position else None,
            created_at=entity.created_at
        )
        
        self.session.add(entity_model)
        await self.session.flush()
        
        return entity_model
    
    async def store_entities(self, entities: List[Entity]) -> List[EntityModel]:
        """
        Store multiple entities in database.
        
        Args:
            entities: List of entities to store
        
        Returns:
            List of stored entity models
        """
        entity_models = []
        
        for entity in entities:
            entity_model = await self.store_entity(entity)
            entity_models.append(entity_model)
        
        return entity_models
    
    async def delete_by_document_id(self, document_id: str) -> int:
        """
        Delete all entities for a document.
        
        Args:
            document_id: Document identifier
        
        Returns:
            Number of entities deleted
        """
        stmt = select(self.model).where(self.model.document_id == document_id)
        result = await self.session.execute(stmt)
        entities = result.scalars().all()
        
        count = 0
        for entity in entities:
            await self.session.delete(entity)
            count += 1
        
        await self.session.flush()
        return count


class RelationshipRepository(BaseRepository[RelationshipModel]):
    """Repository for relationship operations"""
    
    def __init__(self, session: AsyncSession):
        super().__init__(RelationshipModel, session)
    
    async def get_by_relationship_id(self, relationship_id: str) -> Optional[RelationshipModel]:
        """Get relationship by relationship_id"""
        return await self.get_by_id(relationship_id, "relationship_id")
    
    async def get_by_document_id(self, document_id: str) -> List[RelationshipModel]:
        """Get all relationships for a document"""
        stmt = select(self.model).where(self.model.document_id == document_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def get_by_type(
        self,
        relationship_type: RelationshipType,
        document_id: Optional[str] = None
    ) -> List[RelationshipModel]:
        """Get relationships by type, optionally filtered by document"""
        stmt = select(self.model).where(self.model.relationship_type == relationship_type)
        if document_id:
            stmt = stmt.where(self.model.document_id == document_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def get_by_entity(self, entity_id: str) -> List[RelationshipModel]:
        """Get all relationships involving an entity"""
        stmt = select(self.model).where(
            (self.model.source_entity_id == entity_id) |
            (self.model.target_entity_id == entity_id)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def store_relationship(self, relationship: Relationship) -> RelationshipModel:
        """
        Store relationship in database.
        
        Args:
            relationship: Relationship to store
        
        Returns:
            Stored relationship model
        """
        relationship_model = RelationshipModel(
            relationship_id=relationship.relationship_id,
            document_id=relationship.document_id,
            relationship_type=relationship.relationship_type,
            source_entity_id=relationship.source_entity_id,
            target_entity_id=relationship.target_entity_id,
            confidence=relationship.confidence,
            created_at=relationship.created_at
        )
        
        self.session.add(relationship_model)
        await self.session.flush()
        
        return relationship_model
    
    async def store_relationships(
        self,
        relationships: List[Relationship]
    ) -> List[RelationshipModel]:
        """
        Store multiple relationships in database.
        
        Args:
            relationships: List of relationships to store
        
        Returns:
            List of stored relationship models
        """
        relationship_models = []
        
        for relationship in relationships:
            relationship_model = await self.store_relationship(relationship)
            relationship_models.append(relationship_model)
        
        return relationship_models
    
    async def delete_by_document_id(self, document_id: str) -> int:
        """
        Delete all relationships for a document.
        
        Args:
            document_id: Document identifier
        
        Returns:
            Number of relationships deleted
        """
        stmt = select(self.model).where(self.model.document_id == document_id)
        result = await self.session.execute(stmt)
        relationships = result.scalars().all()
        
        count = 0
        for relationship in relationships:
            await self.session.delete(relationship)
            count += 1
        
        await self.session.flush()
        return count
