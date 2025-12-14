"""Relationship extraction service for identifying entity relationships"""

from typing import List, Dict, Optional
import uuid
import structlog

from src.models.entity import Entity, Relationship, RelationshipType, EntityType
from src.models import DocumentType


logger = structlog.get_logger(__name__)


class RelationshipExtractionService:
    """
    Service for extracting relationships between entities based on document type.
    Requirements: 3.1, 3.2, 3.3
    """
    
    def __init__(self):
        """Initialize relationship extraction service"""
        logger.info("relationship_extraction_service_initialized")
    
    async def extract_relationships(
        self,
        document_id: str,
        document_type: str,
        entities: List[Entity],
        text: str
    ) -> List[Relationship]:
        """
        Extract relationships between entities based on document type.
        
        Args:
            document_id: Document identifier
            document_type: Type of document
            entities: List of extracted entities
            text: Original document text
        
        Returns:
            List of identified relationships
        
        Requirement 3.1: Create relationship extraction logic based on document type
        Requirement 3.2: Identify relationships in different document types
        Requirement 3.3: Identify grantor-grantee, borrower-lender, creditor-debtor relationships
        """
        logger.info(
            "extracting_relationships",
            document_id=document_id,
            document_type=document_type,
            entity_count=len(entities)
        )
        
        relationships = []
        
        # Extract relationships based on document type
        if document_type == DocumentType.DEED.value:
            relationships = await self._extract_deed_relationships(
                document_id, entities, text
            )
        elif document_type == DocumentType.MORTGAGE.value:
            relationships = await self._extract_mortgage_relationships(
                document_id, entities, text
            )
        elif document_type == DocumentType.LIEN.value:
            relationships = await self._extract_lien_relationships(
                document_id, entities, text
            )
        else:
            # Generic relationship extraction for other document types
            relationships = await self._extract_generic_relationships(
                document_id, entities, text
            )
        
        logger.info(
            "relationships_extracted",
            document_id=document_id,
            relationship_count=len(relationships)
        )
        
        return relationships
    
    async def _extract_deed_relationships(
        self,
        document_id: str,
        entities: List[Entity],
        text: str
    ) -> List[Relationship]:
        """
        Extract grantor-grantee relationships from deed documents.
        
        Args:
            document_id: Document identifier
            entities: List of entities
            text: Document text
        
        Returns:
            List of relationships
        
        Requirement 3.3: Identify grantor-grantee relationships in deeds
        """
        relationships = []
        
        # Get person and organization entities
        parties = [
            e for e in entities
            if e.entity_type in [EntityType.PERSON, EntityType.ORGANIZATION]
        ]
        
        if len(parties) < 2:
            logger.debug(
                "insufficient_parties_for_deed",
                document_id=document_id,
                party_count=len(parties)
            )
            return relationships
        
        # Identify grantors and grantees based on text context
        grantors = []
        grantees = []
        
        text_lower = text.lower()
        
        for entity in parties:
            # Find entity position in text
            entity_pos = entity.position.start if entity.position else 0
            
            # Look for grantor/grantee keywords near entity
            context_start = max(0, entity_pos - 100)
            context_end = min(len(text), entity_pos + 100)
            context = text_lower[context_start:context_end]
            
            # Check for grantor keywords
            if any(keyword in context for keyword in ['grantor', 'seller', 'conveyor']):
                grantors.append(entity)
            # Check for grantee keywords
            elif any(keyword in context for keyword in ['grantee', 'buyer', 'purchaser']):
                grantees.append(entity)
        
        # If we couldn't identify by keywords, use position heuristic
        # (grantors typically appear before grantees in deeds)
        if not grantors and not grantees and len(parties) >= 2:
            sorted_parties = sorted(
                parties,
                key=lambda e: e.position.start if e.position else 0
            )
            mid_point = len(sorted_parties) // 2
            grantors = sorted_parties[:mid_point]
            grantees = sorted_parties[mid_point:]
        
        # Create grantor-grantee relationships
        for grantor in grantors:
            for grantee in grantees:
                relationship = Relationship(
                    relationship_id=str(uuid.uuid4()),
                    document_id=document_id,
                    relationship_type=RelationshipType.GRANTOR,
                    source_entity_id=grantor.entity_id,
                    target_entity_id=grantee.entity_id,
                    confidence=0.85
                )
                relationships.append(relationship)
                
                # Also create reverse relationship (grantee)
                reverse_relationship = Relationship(
                    relationship_id=str(uuid.uuid4()),
                    document_id=document_id,
                    relationship_type=RelationshipType.GRANTEE,
                    source_entity_id=grantee.entity_id,
                    target_entity_id=grantor.entity_id,
                    confidence=0.85
                )
                relationships.append(reverse_relationship)
        
        return relationships
    
    async def _extract_mortgage_relationships(
        self,
        document_id: str,
        entities: List[Entity],
        text: str
    ) -> List[Relationship]:
        """
        Extract borrower-lender relationships from mortgage documents.
        
        Args:
            document_id: Document identifier
            entities: List of entities
            text: Document text
        
        Returns:
            List of relationships
        
        Requirement 3.3: Identify borrower-lender relationships in mortgages
        """
        relationships = []
        
        # Get person and organization entities
        parties = [
            e for e in entities
            if e.entity_type in [EntityType.PERSON, EntityType.ORGANIZATION]
        ]
        
        if len(parties) < 2:
            logger.debug(
                "insufficient_parties_for_mortgage",
                document_id=document_id,
                party_count=len(parties)
            )
            return relationships
        
        # Identify borrowers and lenders based on text context
        borrowers = []
        lenders = []
        
        text_lower = text.lower()
        
        for entity in parties:
            # Find entity position in text
            entity_pos = entity.position.start if entity.position else 0
            
            # Look for borrower/lender keywords near entity
            context_start = max(0, entity_pos - 100)
            context_end = min(len(text), entity_pos + 100)
            context = text_lower[context_start:context_end]
            
            # Check for borrower keywords
            if any(keyword in context for keyword in ['borrower', 'mortgagor', 'debtor']):
                borrowers.append(entity)
            # Check for lender keywords
            elif any(keyword in context for keyword in ['lender', 'mortgagee', 'creditor', 'bank']):
                lenders.append(entity)
        
        # Heuristic: Organizations are more likely to be lenders
        if not borrowers and not lenders:
            for entity in parties:
                if entity.entity_type == EntityType.ORGANIZATION:
                    lenders.append(entity)
                else:
                    borrowers.append(entity)
        
        # Create borrower-lender relationships
        for borrower in borrowers:
            for lender in lenders:
                relationship = Relationship(
                    relationship_id=str(uuid.uuid4()),
                    document_id=document_id,
                    relationship_type=RelationshipType.BORROWER,
                    source_entity_id=borrower.entity_id,
                    target_entity_id=lender.entity_id,
                    confidence=0.85
                )
                relationships.append(relationship)
                
                # Also create reverse relationship (lender)
                reverse_relationship = Relationship(
                    relationship_id=str(uuid.uuid4()),
                    document_id=document_id,
                    relationship_type=RelationshipType.LENDER,
                    source_entity_id=lender.entity_id,
                    target_entity_id=borrower.entity_id,
                    confidence=0.85
                )
                relationships.append(reverse_relationship)
        
        return relationships
    
    async def _extract_lien_relationships(
        self,
        document_id: str,
        entities: List[Entity],
        text: str
    ) -> List[Relationship]:
        """
        Extract creditor-debtor relationships from lien documents.
        
        Args:
            document_id: Document identifier
            entities: List of entities
            text: Document text
        
        Returns:
            List of relationships
        
        Requirement 3.3: Identify creditor-debtor relationships in liens
        """
        relationships = []
        
        # Get person and organization entities
        parties = [
            e for e in entities
            if e.entity_type in [EntityType.PERSON, EntityType.ORGANIZATION]
        ]
        
        if len(parties) < 2:
            logger.debug(
                "insufficient_parties_for_lien",
                document_id=document_id,
                party_count=len(parties)
            )
            return relationships
        
        # Identify creditors and debtors based on text context
        creditors = []
        debtors = []
        
        text_lower = text.lower()
        
        for entity in parties:
            # Find entity position in text
            entity_pos = entity.position.start if entity.position else 0
            
            # Look for creditor/debtor keywords near entity
            context_start = max(0, entity_pos - 100)
            context_end = min(len(text), entity_pos + 100)
            context = text_lower[context_start:context_end]
            
            # Check for creditor keywords
            if any(keyword in context for keyword in ['creditor', 'claimant', 'lienholder']):
                creditors.append(entity)
            # Check for debtor keywords
            elif any(keyword in context for keyword in ['debtor', 'obligor', 'owner']):
                debtors.append(entity)
        
        # Heuristic: Organizations are more likely to be creditors
        if not creditors and not debtors:
            for entity in parties:
                if entity.entity_type == EntityType.ORGANIZATION:
                    creditors.append(entity)
                else:
                    debtors.append(entity)
        
        # Create creditor-debtor relationships
        for creditor in creditors:
            for debtor in debtors:
                relationship = Relationship(
                    relationship_id=str(uuid.uuid4()),
                    document_id=document_id,
                    relationship_type=RelationshipType.CREDITOR,
                    source_entity_id=creditor.entity_id,
                    target_entity_id=debtor.entity_id,
                    confidence=0.85
                )
                relationships.append(relationship)
                
                # Also create reverse relationship (debtor)
                reverse_relationship = Relationship(
                    relationship_id=str(uuid.uuid4()),
                    document_id=document_id,
                    relationship_type=RelationshipType.DEBTOR,
                    source_entity_id=debtor.entity_id,
                    target_entity_id=creditor.entity_id,
                    confidence=0.85
                )
                relationships.append(reverse_relationship)
        
        return relationships
    
    async def _extract_generic_relationships(
        self,
        document_id: str,
        entities: List[Entity],
        text: str
    ) -> List[Relationship]:
        """
        Extract generic relationships for other document types.
        
        Args:
            document_id: Document identifier
            entities: List of entities
            text: Document text
        
        Returns:
            List of relationships
        """
        # For generic documents, we don't extract specific relationships
        # This could be extended in the future for other document types
        return []
