"""Document classification service for identifying document types"""

import re
from typing import Tuple
from src.models import DocumentType
import structlog

logger = structlog.get_logger(__name__)


class DocumentClassifier:
    """
    Rule-based document classifier for legal documents.
    Uses keyword matching and pattern recognition to classify document types.
    Requirement 1.1, 1.2: Support ingestion of various document types
    """
    
    # Keywords for each document type
    CLASSIFICATION_RULES = {
        DocumentType.DEED: [
            r'\b(warranty deed|quit ?claim deed|grant deed|special warranty deed)\b',
            r'\b(grantor|grantee)\b.*\b(convey|grant|transfer)\b',
            r'\bfor and in consideration of\b',
            r'\bdo hereby grant\b',
        ],
        DocumentType.MORTGAGE: [
            r'\b(mortgage|deed of trust|security agreement)\b',
            r'\b(mortgagor|mortgagee|borrower|lender)\b',
            r'\b(loan|promissory note|indebtedness)\b',
            r'\bprincipal.*interest.*payment\b',
        ],
        DocumentType.LIEN: [
            r'\b(lien|mechanic\'?s lien|tax lien|judgment lien)\b',
            r'\b(creditor|debtor|claimant)\b',
            r'\bnotice of lien\b',
            r'\bclaim of lien\b',
        ],
        DocumentType.RELEASE: [
            r'\b(release|satisfaction|discharge|reconveyance)\b',
            r'\b(release of mortgage|satisfaction of mortgage)\b',
            r'\b(release of lien|satisfaction of lien)\b',
            r'\bfully paid and satisfied\b',
        ],
        DocumentType.EASEMENT: [
            r'\b(easement|right of way|access agreement)\b',
            r'\b(dominant estate|servient estate)\b',
            r'\beasement agreement\b',
            r'\bperpetual easement\b',
        ],
        DocumentType.PROBATE: [
            r'\b(probate|estate|will|testament|intestate)\b',
            r'\b(executor|administrator|personal representative)\b',
            r'\b(letters testamentary|letters of administration)\b',
            r'\b(decedent|deceased|heir)\b',
        ],
        DocumentType.SURVEY: [
            r'\b(survey|plat|boundary|surveyor)\b',
            r'\b(metes and bounds|lot|block|subdivision)\b',
            r'\b(professional land surveyor|registered surveyor)\b',
            r'\bcertificate of survey\b',
        ],
    }
    
    def __init__(self):
        """Initialize document classifier"""
        # Compile regex patterns for efficiency
        self.compiled_rules = {
            doc_type: [re.compile(pattern, re.IGNORECASE) for pattern in patterns]
            for doc_type, patterns in self.CLASSIFICATION_RULES.items()
        }
    
    def classify_by_filename(self, filename: str) -> Tuple[DocumentType, float]:
        """
        Classify document based on filename.
        Returns (document_type, confidence)
        """
        filename_lower = filename.lower()
        
        # Check for obvious keywords in filename
        if any(word in filename_lower for word in ['deed', 'warranty', 'quitclaim']):
            return DocumentType.DEED, 0.8
        elif any(word in filename_lower for word in ['mortgage', 'loan', 'note']):
            return DocumentType.MORTGAGE, 0.8
        elif 'lien' in filename_lower:
            return DocumentType.LIEN, 0.8
        elif any(word in filename_lower for word in ['release', 'satisfaction', 'discharge']):
            return DocumentType.RELEASE, 0.8
        elif 'easement' in filename_lower:
            return DocumentType.EASEMENT, 0.8
        elif any(word in filename_lower for word in ['probate', 'will', 'estate']):
            return DocumentType.PROBATE, 0.8
        elif 'survey' in filename_lower:
            return DocumentType.SURVEY, 0.8
        
        return DocumentType.UNKNOWN, 0.0
    
    def classify_by_content(self, text: str) -> Tuple[DocumentType, float]:
        """
        Classify document based on text content.
        Returns (document_type, confidence)
        """
        if not text or len(text.strip()) < 50:
            return DocumentType.UNKNOWN, 0.0
        
        # Score each document type based on pattern matches
        scores = {}
        for doc_type, patterns in self.compiled_rules.items():
            match_count = sum(1 for pattern in patterns if pattern.search(text))
            if match_count > 0:
                # Confidence based on number of matching patterns
                confidence = min(0.95, 0.5 + (match_count * 0.15))
                scores[doc_type] = confidence
        
        if not scores:
            return DocumentType.UNKNOWN, 0.0
        
        # Return document type with highest confidence
        best_type = max(scores.items(), key=lambda x: x[1])
        return best_type[0], best_type[1]
    
    def classify(
        self,
        filename: str,
        text_sample: str = ""
    ) -> Tuple[DocumentType, float]:
        """
        Classify document using both filename and content.
        Returns (document_type, confidence)
        
        Requirement 1.3: Normalize document metadata including document type
        """
        # Try filename classification first
        filename_type, filename_conf = self.classify_by_filename(filename)
        
        # If we have text content, use it for classification
        if text_sample:
            content_type, content_conf = self.classify_by_content(text_sample)
            
            # If both agree and have good confidence, boost confidence
            if filename_type == content_type and filename_type != DocumentType.UNKNOWN:
                combined_conf = min(0.98, (filename_conf + content_conf) / 2 + 0.1)
                logger.info(
                    "document_classified",
                    document_type=filename_type,
                    confidence=combined_conf,
                    method="combined"
                )
                return filename_type, combined_conf
            
            # If content classification has higher confidence, use it
            if content_conf > filename_conf:
                logger.info(
                    "document_classified",
                    document_type=content_type,
                    confidence=content_conf,
                    method="content"
                )
                return content_type, content_conf
        
        # Fall back to filename classification
        logger.info(
            "document_classified",
            document_type=filename_type,
            confidence=filename_conf,
            method="filename"
        )
        return filename_type, filename_conf


# Global classifier instance
document_classifier = DocumentClassifier()
