"""Entity extraction service for processing OCR text and extracting entities"""

from typing import List, Tuple, Dict, Any
import structlog

from src.services.legal_nlp_service import LegalNLPService
from src.models.entity import Entity, Relationship
from src.repositories.entity_repository import EntityRepository, RelationshipRepository


logger = structlog.get_logger(__name__)


class EntityExtractionService:
    """
    Service for extracting entities and relationships from document text.
    Requirements: 3.1, 3.2, 3.3, 3.4, 3.5
    """
    
    def __init__(
        self,
        entity_repository: EntityRepository,
        relationship_repository: RelationshipRepository,
        nlp_service: LegalNLPService = None
    ):
        """
        Initialize entity extraction service.
        
        Args:
            entity_repository: Repository for storing entities
            relationship_repository: Repository for storing relationships
            nlp_service: Legal NLP service (optional, will create if not provided)
        """
        self.entity_repository = entity_repository
        self.relationship_repository = relationship_repository
        
        # Initialize NLP service
        if nlp_service:
            self.nlp_service = nlp_service
        else:
            self.nlp_service = LegalNLPService()
        
        logger.info("entity_extraction_service_initialized")
    
    async def extract_and_store_entities(
        self,
        document_id: str,
        text: str,
        document_type: str
    ) -> Tuple[List[Entity], float]:
        """
        Extract entities from text and store in database.
        
        Args:
            document_id: Document identifier
            text: Document text from OCR
            document_type: Type of document
        
        Returns:
            Tuple of (list of entities, overall confidence)
        
        Requirement 3.1: Extract and classify entities from OCR text
        Requirement 3.4: Calculate confidence scores for each extracted entity
        Requirement 3.5: Normalize extracted dates to ISO 8601 format
        """
        logger.info(
            "extracting_entities_from_document",
            document_id=document_id,
            document_type=document_type,
            text_length=len(text)
        )
        
        try:
            # Extract entities using NLP service
            entities, confidence = await self.nlp_service.extract_entities(
                document_id=document_id,
                text=text,
                document_type=document_type
            )
            
            # Store entities in database
            if entities:
                await self.entity_repository.store_entities(entities)
                logger.info(
                    "entities_stored",
                    document_id=document_id,
                    entity_count=len(entities)
                )
            
            return entities, confidence
            
        except Exception as e:
            logger.error(
                "entity_extraction_failed",
                document_id=document_id,
                error=str(e)
            )
            raise
    
    async def get_entities_by_document(
        self,
        document_id: str
    ) -> List[Entity]:
        """
        Get all entities for a document.
        
        Args:
            document_id: Document identifier
        
        Returns:
            List of entities
        """
        entity_models = await self.entity_repository.get_by_document_id(document_id)
        
        entities = []
        for model in entity_models:
            from src.models.entity import TextPosition
            
            entity = Entity(
                entity_id=model.entity_id,
                document_id=model.document_id,
                entity_type=model.entity_type,
                value=model.value,
                normalized_value=model.normalized_value,
                confidence=model.confidence,
                position=TextPosition(
                    start=model.position_start,
                    end=model.position_end,
                    page=model.position_page
                ) if model.position_start is not None else None,
                created_at=model.created_at
            )
            entities.append(entity)
        
        return entities
    
    async def store_relationships(
        self,
        relationships: List[Relationship]
    ) -> List[Relationship]:
        """
        Store relationships in database.
        
        Args:
            relationships: List of relationships to store
        
        Returns:
            List of stored relationships
        """
        if not relationships:
            return []
        
        try:
            await self.relationship_repository.store_relationships(relationships)
            logger.info(
                "relationships_stored",
                relationship_count=len(relationships)
            )
            return relationships
            
        except Exception as e:
            logger.error(
                "relationship_storage_failed",
                error=str(e)
            )
            raise
    
    async def get_relationships_by_document(
        self,
        document_id: str
    ) -> List[Relationship]:
        """
        Get all relationships for a document.
        
        Args:
            document_id: Document identifier
        
        Returns:
            List of relationships
        """
        relationship_models = await self.relationship_repository.get_by_document_id(
            document_id
        )
        
        relationships = []
        for model in relationship_models:
            relationship = Relationship(
                relationship_id=model.relationship_id,
                document_id=model.document_id,
                relationship_type=model.relationship_type,
                source_entity_id=model.source_entity_id,
                target_entity_id=model.target_entity_id,
                confidence=model.confidence,
                created_at=model.created_at
            )
            relationships.append(relationship)
        
        return relationships
    
    def serialize_entities(self, entities: List[Entity]) -> List[Dict[str, Any]]:
        """
        Serialize entities to dictionary format for message payload.
        
        Args:
            entities: List of entities
        
        Returns:
            List of entity dictionaries
        """
        return [
            {
                "entity_id": e.entity_id,
                "document_id": e.document_id,
                "entity_type": e.entity_type.value,
                "value": e.value,
                "normalized_value": e.normalized_value,
                "confidence": e.confidence,
                "position": {
                    "start": e.position.start,
                    "end": e.position.end,
                    "page": e.position.page
                } if e.position else None
            }
            for e in entities
        ]
    
    def serialize_relationships(
        self,
        relationships: List[Relationship]
    ) -> List[Dict[str, Any]]:
        """
        Serialize relationships to dictionary format for message payload.
        
        Args:
            relationships: List of relationships
        
        Returns:
            List of relationship dictionaries
        """
        return [
            {
                "relationship_id": r.relationship_id,
                "document_id": r.document_id,
                "relationship_type": r.relationship_type.value,
                "source_entity_id": r.source_entity_id,
                "target_entity_id": r.target_entity_id,
                "confidence": r.confidence
            }
            for r in relationships
        ]
