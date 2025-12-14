"""Legal NLP service with custom spaCy model for entity extraction"""

import re
from typing import List, Dict, Tuple, Optional
from datetime import datetime
from dateutil import parser as date_parser
import structlog
import spacy
from spacy.matcher import Matcher
from spacy.tokens import Doc, Span

from src.models.entity import Entity, EntityType, TextPosition


logger = structlog.get_logger(__name__)


class LegalNLPService:
    """
    Legal NLP service for extracting entities from legal documents.
    Uses custom spaCy model with legal entity types and patterns.
    Requirements: 3.1, 3.2, 3.3, 3.4, 3.5
    """
    
    def __init__(self, model_name: str = "en_core_web_sm"):
        """
        Initialize Legal NLP service.
        
        Args:
            model_name: spaCy model name to load
        """
        # Load spaCy model
        try:
            self.nlp = spacy.load(model_name)
        except OSError:
            logger.warning(
                "spacy_model_not_found",
                model=model_name,
                message="Downloading model..."
            )
            import subprocess
            subprocess.run(["python", "-m", "spacy", "download", model_name])
            self.nlp = spacy.load(model_name)
        
        # Add custom entity ruler for legal terminology
        if "entity_ruler" not in self.nlp.pipe_names:
            ruler = self.nlp.add_pipe("entity_ruler", before="ner")
            ruler.add_patterns(self._get_legal_patterns())
        
        # Initialize matcher for custom patterns
        self.matcher = Matcher(self.nlp.vocab)
        self._add_custom_patterns()
        
        # Confidence thresholds
        self.min_confidence = 0.5
        
        logger.info("legal_nlp_service_initialized", model=model_name)
    
    def _get_legal_patterns(self) -> List[Dict]:
        """
        Get custom entity patterns for legal terminology.
        
        Returns:
            List of entity patterns for spaCy EntityRuler
        
        Requirement 3.1: Custom entity recognition patterns for legal terminology
        """
        patterns = [
            # Legal document types
            {"label": "LEGAL_DOC", "pattern": [{"LOWER": "warranty"}, {"LOWER": "deed"}]},
            {"label": "LEGAL_DOC", "pattern": [{"LOWER": "quitclaim"}, {"LOWER": "deed"}]},
            {"label": "LEGAL_DOC", "pattern": [{"LOWER": "deed"}, {"LOWER": "of"}, {"LOWER": "trust"}]},
            {"label": "LEGAL_DOC", "pattern": [{"LOWER": "mortgage"}]},
            {"label": "LEGAL_DOC", "pattern": [{"LOWER": "promissory"}, {"LOWER": "note"}]},
            {"label": "LEGAL_DOC", "pattern": [{"LOWER": "lien"}]},
            {"label": "LEGAL_DOC", "pattern": [{"LOWER": "easement"}]},
            
            # Legal roles
            {"label": "LEGAL_ROLE", "pattern": [{"LOWER": "grantor"}]},
            {"label": "LEGAL_ROLE", "pattern": [{"LOWER": "grantee"}]},
            {"label": "LEGAL_ROLE", "pattern": [{"LOWER": "borrower"}]},
            {"label": "LEGAL_ROLE", "pattern": [{"LOWER": "lender"}]},
            {"label": "LEGAL_ROLE", "pattern": [{"LOWER": "creditor"}]},
            {"label": "LEGAL_ROLE", "pattern": [{"LOWER": "debtor"}]},
            {"label": "LEGAL_ROLE", "pattern": [{"LOWER": "trustee"}]},
            {"label": "LEGAL_ROLE", "pattern": [{"LOWER": "beneficiary"}]},
            
            # Legal terms
            {"label": "LEGAL_TERM", "pattern": [{"LOWER": "consideration"}]},
            {"label": "LEGAL_TERM", "pattern": [{"LOWER": "legal"}, {"LOWER": "description"}]},
            {"label": "LEGAL_TERM", "pattern": [{"LOWER": "recording"}, {"LOWER": "date"}]},
            {"label": "LEGAL_TERM", "pattern": [{"LOWER": "execution"}, {"LOWER": "date"}]},
            {"label": "LEGAL_TERM", "pattern": [{"LOWER": "parcel"}, {"LOWER": "number"}]},
            {"label": "LEGAL_TERM", "pattern": [{"LOWER": "book"}]},
            {"label": "LEGAL_TERM", "pattern": [{"LOWER": "page"}]},
        ]
        
        return patterns
    
    def _add_custom_patterns(self) -> None:
        """
        Add custom matcher patterns for complex entity extraction.
        
        Requirement 3.1: Implement custom entity recognition patterns
        """
        # Pattern for monetary amounts
        self.matcher.add("MONEY_AMOUNT", [
            [{"TEXT": "$"}, {"IS_DIGIT": True}],
            [{"TEXT": "$"}, {"IS_DIGIT": True}, {"TEXT": ","}, {"IS_DIGIT": True}],
            [{"LOWER": {"IN": ["dollars", "dollar"]}}, {"IS_DIGIT": True}],
        ])
        
        # Pattern for legal descriptions
        self.matcher.add("LEGAL_DESC", [
            [{"LOWER": "lot"}, {"IS_DIGIT": True}],
            [{"LOWER": "block"}, {"IS_DIGIT": True}],
            [{"LOWER": "section"}, {"IS_DIGIT": True}],
            [{"LOWER": "township"}, {"IS_DIGIT": True}],
            [{"LOWER": "range"}, {"IS_DIGIT": True}],
        ])
        
        # Pattern for parcel numbers
        self.matcher.add("PARCEL_NUM", [
            [{"LOWER": "parcel"}, {"TEXT": {"REGEX": r"\d+"}}],
            [{"LOWER": "parcel"}, {"LOWER": "number"}, {"TEXT": {"REGEX": r"\d+"}}],
        ])
    
    async def extract_entities(
        self,
        document_id: str,
        text: str,
        document_type: str
    ) -> Tuple[List[Entity], float]:
        """
        Extract entities from document text.
        
        Args:
            document_id: Document identifier
            text: Document text from OCR
            document_type: Type of document
        
        Returns:
            Tuple of (list of entities, overall confidence)
        
        Requirement 3.1: Extract and classify entities from OCR text
        Requirement 3.2: Extract entities based on document type
        Requirement 3.4: Calculate confidence scores for each extracted entity
        """
        logger.info(
            "extracting_entities",
            document_id=document_id,
            text_length=len(text),
            document_type=document_type
        )
        
        entities = []
        
        # Process text with spaCy
        doc = self.nlp(text)
        
        # Extract named entities from spaCy
        spacy_entities = await self._extract_spacy_entities(document_id, doc)
        entities.extend(spacy_entities)
        
        # Extract dates
        date_entities = await self._extract_dates(document_id, text)
        entities.extend(date_entities)
        
        # Extract monetary amounts
        amount_entities = await self._extract_amounts(document_id, text)
        entities.extend(amount_entities)
        
        # Extract legal descriptions
        legal_desc_entities = await self._extract_legal_descriptions(document_id, text)
        entities.extend(legal_desc_entities)
        
        # Calculate overall confidence
        overall_confidence = (
            sum(e.confidence for e in entities) / len(entities)
            if entities else 0.0
        )
        
        logger.info(
            "entities_extracted",
            document_id=document_id,
            entity_count=len(entities),
            confidence=overall_confidence
        )
        
        return entities, overall_confidence
    
    async def _extract_spacy_entities(
        self,
        document_id: str,
        doc: Doc
    ) -> List[Entity]:
        """
        Extract entities using spaCy NER.
        
        Args:
            document_id: Document identifier
            doc: spaCy Doc object
        
        Returns:
            List of extracted entities
        
        Requirement 3.1: Extract person and organization entities
        """
        entities = []
        
        for ent in doc.ents:
            entity_type = None
            confidence = 0.85  # Default confidence for spaCy entities
            
            # Map spaCy entity types to our entity types
            if ent.label_ == "PERSON":
                entity_type = EntityType.PERSON
            elif ent.label_ in ["ORG", "ORGANIZATION"]:
                entity_type = EntityType.ORGANIZATION
            elif ent.label_ in ["GPE", "LOC", "FAC"]:
                # Geographic/location entities might be part of property description
                entity_type = EntityType.PROPERTY
                confidence = 0.7  # Lower confidence for inferred property
            
            if entity_type:
                # Normalize entity value
                normalized_value = self._normalize_entity_value(
                    ent.text,
                    entity_type
                )
                
                entity = Entity(
                    entity_id=self._generate_entity_id(),
                    document_id=document_id,
                    entity_type=entity_type,
                    value=ent.text,
                    normalized_value=normalized_value,
                    confidence=confidence,
                    position=TextPosition(
                        start=ent.start_char,
                        end=ent.end_char,
                        page=1  # Page tracking would need enhancement
                    )
                )
                entities.append(entity)
        
        return entities
    
    async def _extract_dates(
        self,
        document_id: str,
        text: str
    ) -> List[Entity]:
        """
        Extract and normalize dates from text.
        
        Args:
            document_id: Document identifier
            text: Document text
        
        Returns:
            List of date entities
        
        Requirement 3.4: Normalize extracted dates to ISO 8601 format
        Requirement 3.5: Add entity normalization logic for date formats
        """
        entities = []
        
        # Common date patterns in legal documents
        date_patterns = [
            r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b',  # MM/DD/YYYY or MM-DD-YYYY
            r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b',  # Month DD, YYYY
            r'\b\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}\b',  # DD Month YYYY
            r'\b\d{4}-\d{2}-\d{2}\b',  # ISO format YYYY-MM-DD
        ]
        
        for pattern in date_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                date_str = match.group()
                
                try:
                    # Parse and normalize date
                    parsed_date = date_parser.parse(date_str, fuzzy=False)
                    normalized_date = parsed_date.strftime("%Y-%m-%d")
                    
                    entity = Entity(
                        entity_id=self._generate_entity_id(),
                        document_id=document_id,
                        entity_type=EntityType.DATE,
                        value=date_str,
                        normalized_value=normalized_date,
                        confidence=0.9,
                        position=TextPosition(
                            start=match.start(),
                            end=match.end(),
                            page=1
                        )
                    )
                    entities.append(entity)
                    
                except (ValueError, OverflowError):
                    logger.debug(
                        "date_parse_failed",
                        date_str=date_str,
                        document_id=document_id
                    )
                    continue
        
        return entities
    
    async def _extract_amounts(
        self,
        document_id: str,
        text: str
    ) -> List[Entity]:
        """
        Extract monetary amounts from text.
        
        Args:
            document_id: Document identifier
            text: Document text
        
        Returns:
            List of amount entities
        
        Requirement 3.2: Extract consideration amount
        Requirement 3.5: Add entity normalization logic for amounts
        """
        entities = []
        
        # Monetary amount patterns
        amount_patterns = [
            r'\$\s*[\d,]+\.?\d*',  # $1,000.00
            r'(?:USD|US\$)\s*[\d,]+\.?\d*',  # USD 1,000.00
            r'[\d,]+\.?\d*\s*(?:dollars|Dollars|DOLLARS)',  # 1,000.00 dollars
        ]
        
        for pattern in amount_patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                amount_str = match.group()
                
                try:
                    # Extract numeric value
                    numeric_str = re.sub(r'[^\d.]', '', amount_str)
                    amount_value = float(numeric_str)
                    
                    # Normalize to standard format
                    normalized_amount = f"{amount_value:.2f}"
                    
                    entity = Entity(
                        entity_id=self._generate_entity_id(),
                        document_id=document_id,
                        entity_type=EntityType.AMOUNT,
                        value=amount_str,
                        normalized_value=normalized_amount,
                        confidence=0.95,
                        position=TextPosition(
                            start=match.start(),
                            end=match.end(),
                            page=1
                        )
                    )
                    entities.append(entity)
                    
                except ValueError:
                    logger.debug(
                        "amount_parse_failed",
                        amount_str=amount_str,
                        document_id=document_id
                    )
                    continue
        
        return entities
    
    async def _extract_legal_descriptions(
        self,
        document_id: str,
        text: str
    ) -> List[Entity]:
        """
        Extract legal property descriptions from text.
        
        Args:
            document_id: Document identifier
            text: Document text
        
        Returns:
            List of legal description entities
        
        Requirement 3.1: Extract property legal description
        """
        entities = []
        
        # Legal description patterns
        legal_desc_patterns = [
            r'Lot\s+\d+[,\s]+Block\s+\d+[^.]{0,200}',  # Lot and Block
            r'Section\s+\d+[,\s]+Township\s+\d+[^.]{0,200}',  # Section and Township
            r'Parcel\s+(?:Number|No\.?|#)\s*:?\s*[\w\d-]+',  # Parcel number
            r'(?:being|described as)[^.]{10,300}(?:recorded|filed)',  # General legal description
        ]
        
        for pattern in legal_desc_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                legal_desc = match.group().strip()
                
                # Normalize by removing extra whitespace
                normalized_desc = ' '.join(legal_desc.split())
                
                entity = Entity(
                    entity_id=self._generate_entity_id(),
                    document_id=document_id,
                    entity_type=EntityType.LEGAL_DESCRIPTION,
                    value=legal_desc,
                    normalized_value=normalized_desc,
                    confidence=0.8,
                    position=TextPosition(
                        start=match.start(),
                        end=match.end(),
                        page=1
                    )
                )
                entities.append(entity)
        
        return entities
    
    def _normalize_entity_value(
        self,
        value: str,
        entity_type: EntityType
    ) -> str:
        """
        Normalize entity value based on type.
        
        Args:
            value: Raw entity value
            entity_type: Entity type
        
        Returns:
            Normalized value
        
        Requirement 3.5: Add entity normalization logic for name variations
        """
        # Remove extra whitespace
        normalized = ' '.join(value.split())
        
        if entity_type == EntityType.PERSON:
            # Normalize person names (title case, remove extra punctuation)
            normalized = normalized.title()
            normalized = re.sub(r'[^\w\s\'-]', '', normalized)
        
        elif entity_type == EntityType.ORGANIZATION:
            # Normalize organization names (standardize abbreviations)
            normalized = normalized.upper()
            # Standardize common abbreviations
            normalized = normalized.replace('CORP.', 'CORPORATION')
            normalized = normalized.replace('INC.', 'INCORPORATED')
            normalized = normalized.replace('LLC', 'LIMITED LIABILITY COMPANY')
            normalized = normalized.replace('L.L.C.', 'LIMITED LIABILITY COMPANY')
        
        elif entity_type == EntityType.PROPERTY:
            # Normalize property references
            normalized = normalized.title()
        
        return normalized
    
    def _generate_entity_id(self) -> str:
        """Generate unique entity ID"""
        import uuid
        return str(uuid.uuid4())
