"""Handwriting recognition service for handwritten documents"""

from typing import List, Tuple, Optional
import structlog

import numpy as np
from PIL import Image
import cv2
import pytesseract

from src.models.validation import PageOCRResult, BoundingBox


logger = structlog.get_logger(__name__)


class HandwritingRecognitionService:
    """
    Handwriting recognition service for processing handwritten text.
    Requirements: 1.2
    """
    
    def __init__(self):
        """Initialize handwriting recognition service"""
        self.min_confidence = 0.0
        logger.info("handwriting_recognition_service_initialized")
    
    async def process_handwritten_page(
        self,
        image: Image.Image,
        page_number: int
    ) -> PageOCRResult:
        """
        Process page with handwritten text.
        
        Args:
            image: PIL Image containing handwritten text
            page_number: Page number
        
        Returns:
            PageOCRResult with extracted handwritten text
        
        Requirement 1.2: Handwritten text recognition
        """
        logger.info("processing_handwritten_page", page_number=page_number)
        
        try:
            # Preprocess image for handwriting
            preprocessed = await self._preprocess_handwriting(image)
            
            # Use Tesseract with handwriting-optimized config
            # Note: For production, consider using specialized models like:
            # - Google Cloud Vision API
            # - AWS Textract
            # - Azure Computer Vision
            # - TrOCR (Transformer-based OCR)
            ocr_data = pytesseract.image_to_data(
                preprocessed,
                output_type=pytesseract.Output.DICT,
                config='--psm 6 --oem 1'  # Assume uniform block of text, LSTM engine
            )
            
            # Extract text and confidence
            text_parts = []
            confidences = []
            bounding_boxes = []
            
            n_boxes = len(ocr_data['text'])
            for i in range(n_boxes):
                text = ocr_data['text'][i].strip()
                conf = float(ocr_data['conf'][i])
                
                if text and conf > self.min_confidence:
                    text_parts.append(text)
                    confidences.append(conf)
                    
                    # Create bounding box
                    bbox = BoundingBox(
                        x=ocr_data['left'][i],
                        y=ocr_data['top'][i],
                        width=ocr_data['width'][i],
                        height=ocr_data['height'][i],
                        confidence=conf / 100.0,
                        text=text
                    )
                    bounding_boxes.append(bbox)
            
            # Combine text
            page_text = " ".join(text_parts)
            
            # Calculate average confidence
            avg_confidence = (
                sum(confidences) / len(confidences) / 100.0
                if confidences else 0.0
            )
            
            result = PageOCRResult(
                page_number=page_number,
                text=page_text,
                confidence=avg_confidence,
                bounding_boxes=bounding_boxes
            )
            
            logger.info(
                "handwritten_page_processed",
                page_number=page_number,
                confidence=avg_confidence,
                text_length=len(page_text)
            )
            
            return result
            
        except Exception as e:
            logger.error(
                "handwriting_processing_failed",
                page_number=page_number,
                error=str(e)
            )
            raise
    
    async def detect_handwriting_regions(
        self,
        image: Image.Image
    ) -> List[Tuple[int, int, int, int]]:
        """
        Detect regions in image that contain handwriting.
        
        Args:
            image: PIL Image
        
        Returns:
            List of bounding boxes (x, y, width, height) for handwritten regions
        
        Requirement 1.2: Route handwritten sections to appropriate OCR engine
        """
        # Convert to OpenCV format
        img_array = np.array(image)
        
        # Convert to grayscale
        if len(img_array.shape) == 3:
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        else:
            gray = img_array
        
        # Apply binary threshold
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        # Find contours
        contours, _ = cv2.findContours(
            binary,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )
        
        # Filter and extract bounding boxes
        regions = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            
            # Filter by size (adjust thresholds as needed)
            if w > 20 and h > 20:
                regions.append((x, y, w, h))
        
        logger.debug(
            "handwriting_regions_detected",
            region_count=len(regions)
        )
        
        return regions
    
    async def _preprocess_handwriting(self, image: Image.Image) -> Image.Image:
        """
        Preprocess image specifically for handwriting recognition.
        
        Args:
            image: Input PIL Image
        
        Returns:
            Preprocessed PIL Image
        """
        # Convert to OpenCV format
        img_array = np.array(image)
        
        # Convert to grayscale
        if len(img_array.shape) == 3:
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        else:
            gray = img_array
        
        # Apply bilateral filter to reduce noise while preserving edges
        filtered = cv2.bilateralFilter(gray, 9, 75, 75)
        
        # Apply adaptive thresholding
        binary = cv2.adaptiveThreshold(
            filtered,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            15,
            3
        )
        
        # Apply morphological operations to connect broken strokes
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
        morphed = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
        
        # Convert back to PIL Image
        preprocessed = Image.fromarray(morphed)
        
        return preprocessed
    
    async def combine_results(
        self,
        machine_printed_result: PageOCRResult,
        handwritten_result: PageOCRResult
    ) -> PageOCRResult:
        """
        Combine machine-printed and handwritten text results.
        
        Args:
            machine_printed_result: OCR result from machine-printed text
            handwritten_result: OCR result from handwritten text
        
        Returns:
            Combined PageOCRResult
        
        Requirement 1.2: Combine machine-printed and handwritten text results
        """
        # Combine text
        combined_text = f"{machine_printed_result.text}\n{handwritten_result.text}"
        
        # Calculate weighted confidence
        total_chars = len(machine_printed_result.text) + len(handwritten_result.text)
        if total_chars > 0:
            mp_weight = len(machine_printed_result.text) / total_chars
            hw_weight = len(handwritten_result.text) / total_chars
            combined_confidence = (
                machine_printed_result.confidence * mp_weight +
                handwritten_result.confidence * hw_weight
            )
        else:
            combined_confidence = 0.0
        
        # Combine bounding boxes
        combined_boxes = (
            machine_printed_result.bounding_boxes +
            handwritten_result.bounding_boxes
        )
        
        # Sort by position (top to bottom, left to right)
        combined_boxes.sort(key=lambda b: (b.y, b.x))
        
        result = PageOCRResult(
            page_number=machine_printed_result.page_number,
            text=combined_text,
            confidence=combined_confidence,
            bounding_boxes=combined_boxes
        )
        
        logger.info(
            "results_combined",
            page_number=result.page_number,
            combined_confidence=combined_confidence
        )
        
        return result
