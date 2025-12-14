"""OCR processing service with image preprocessing and confidence scoring"""

import io
import tempfile
from typing import List, Tuple, Optional
from pathlib import Path
import structlog

import pytesseract
from PIL import Image, ImageEnhance, ImageFilter
import cv2
import numpy as np
from PyPDF2 import PdfReader

from src.models.validation import OCRResult, PageOCRResult, BoundingBox
from src.services.handwriting_recognition_service import HandwritingRecognitionService


logger = structlog.get_logger(__name__)


class OCRService:
    """
    OCR processing service with image preprocessing and confidence scoring.
    Requirements: 1.1, 1.2
    """
    
    def __init__(
        self,
        tesseract_cmd: Optional[str] = None,
        enable_handwriting: bool = True
    ):
        """
        Initialize OCR service.
        
        Args:
            tesseract_cmd: Path to tesseract executable (optional)
            enable_handwriting: Enable handwriting recognition (default: True)
        """
        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        
        self.min_confidence = 0.0
        self.target_dpi = 300
        self.enable_handwriting = enable_handwriting
        
        # Initialize handwriting recognition service
        if enable_handwriting:
            self.handwriting_service = HandwritingRecognitionService()
        else:
            self.handwriting_service = None
        
        logger.info(
            "ocr_service_initialized",
            handwriting_enabled=enable_handwriting
        )
    
    async def process_document(
        self,
        document_id: str,
        file_path: str,
        file_type: str
    ) -> OCRResult:
        """
        Process document and extract text with OCR.
        
        Args:
            document_id: Document identifier
            file_path: Path to document file
            file_type: File type (pdf, png, jpg, etc.)
        
        Returns:
            OCRResult with extracted text and confidence scores
        
        Requirement 1.1: Extract text with >95% accuracy for machine-printed text
        """
        logger.info(
            "ocr_processing_started",
            document_id=document_id,
            file_type=file_type
        )
        
        start_time = __import__('time').time()
        
        try:
            # Extract images from document
            images = await self._extract_images(file_path, file_type)
            
            # Process each page
            page_results = []
            all_text = []
            total_confidence = 0.0
            
            for page_num, image in enumerate(images, start=1):
                page_result = await self._process_page(
                    image=image,
                    page_number=page_num
                )
                page_results.append(page_result)
                all_text.append(page_result.text)
                total_confidence += page_result.confidence
            
            # Calculate overall confidence
            overall_confidence = (
                total_confidence / len(page_results) if page_results else 0.0
            )
            
            # Combine all text
            extracted_text = "\n\n".join(all_text)
            
            processing_time = __import__('time').time() - start_time
            
            result = OCRResult(
                document_id=document_id,
                extracted_text=extracted_text,
                confidence=overall_confidence,
                page_results=page_results,
                processing_time=processing_time
            )
            
            logger.info(
                "ocr_processing_completed",
                document_id=document_id,
                page_count=len(page_results),
                confidence=overall_confidence,
                processing_time=processing_time
            )
            
            return result
            
        except Exception as e:
            logger.error(
                "ocr_processing_failed",
                document_id=document_id,
                error=str(e)
            )
            raise
    
    async def _extract_images(
        self,
        file_path: str,
        file_type: str
    ) -> List[Image.Image]:
        """
        Extract images from document file.
        
        Args:
            file_path: Path to document file
            file_type: File type
        
        Returns:
            List of PIL Images (one per page)
        """
        images = []
        
        if file_type.lower() == 'pdf':
            # Extract images from PDF
            images = await self._extract_pdf_images(file_path)
        else:
            # Load single image
            image = Image.open(file_path)
            images.append(image)
        
        return images
    
    async def _extract_pdf_images(self, pdf_path: str) -> List[Image.Image]:
        """
        Extract images from PDF file.
        
        Args:
            pdf_path: Path to PDF file
        
        Returns:
            List of PIL Images
        """
        images = []
        
        try:
            # Use pdf2image if available, otherwise use PyPDF2
            try:
                from pdf2image import convert_from_path
                images = convert_from_path(pdf_path, dpi=self.target_dpi)
            except ImportError:
                # Fallback: Try to extract images from PDF
                logger.warning(
                    "pdf2image_not_available",
                    message="Using fallback PDF processing"
                )
                reader = PdfReader(pdf_path)
                for page in reader.pages:
                    # This is a simplified approach
                    # In production, consider using pdf2image
                    pass
        
        except Exception as e:
            logger.error("pdf_extraction_failed", error=str(e))
            raise
        
        return images
    
    async def _process_page(
        self,
        image: Image.Image,
        page_number: int
    ) -> PageOCRResult:
        """
        Process single page with OCR.
        
        Args:
            image: PIL Image
            page_number: Page number
        
        Returns:
            PageOCRResult with text and confidence
        
        Requirement 1.1: Page-by-page OCR processing with confidence scoring
        Requirement 1.2: Route handwritten sections to appropriate OCR engine
        """
        logger.debug("processing_page", page_number=page_number)
        
        # Preprocess image
        preprocessed = await self.preprocess_image(image)
        
        # Perform OCR with detailed data
        ocr_data = pytesseract.image_to_data(
            preprocessed,
            output_type=pytesseract.Output.DICT,
            config='--psm 1'  # Automatic page segmentation with OSD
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
        
        # If handwriting recognition is enabled and confidence is low,
        # try handwriting recognition
        if (self.enable_handwriting and 
            self.handwriting_service and 
            avg_confidence < 0.7):
            
            logger.info(
                "attempting_handwriting_recognition",
                page_number=page_number,
                machine_confidence=avg_confidence
            )
            
            try:
                handwriting_result = await self.handwriting_service.process_handwritten_page(
                    image=image,
                    page_number=page_number
                )
                
                # Combine results if handwriting recognition has better confidence
                if handwriting_result.confidence > avg_confidence:
                    result = await self.handwriting_service.combine_results(
                        machine_printed_result=result,
                        handwritten_result=handwriting_result
                    )
                    logger.info(
                        "handwriting_recognition_improved_result",
                        page_number=page_number,
                        new_confidence=result.confidence
                    )
            except Exception as e:
                logger.warning(
                    "handwriting_recognition_failed",
                    page_number=page_number,
                    error=str(e)
                )
                # Continue with machine-printed result
        
        logger.debug(
            "page_processed",
            page_number=page_number,
            confidence=result.confidence,
            text_length=len(result.text)
        )
        
        return result
    
    async def preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        Preprocess image for better OCR accuracy.
        Applies deskewing, denoising, and contrast enhancement.
        
        Args:
            image: Input PIL Image
        
        Returns:
            Preprocessed PIL Image
        
        Requirement 1.1: Image preprocessing (deskew, denoise, contrast enhancement)
        """
        # Convert PIL Image to OpenCV format
        img_array = np.array(image)
        
        # Convert to grayscale if needed
        if len(img_array.shape) == 3:
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        else:
            gray = img_array
        
        # Apply deskewing
        deskewed = self._deskew_image(gray)
        
        # Apply denoising
        denoised = cv2.fastNlMeansDenoising(deskewed, h=10)
        
        # Apply adaptive thresholding for better contrast
        binary = cv2.adaptiveThreshold(
            denoised,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            11,
            2
        )
        
        # Convert back to PIL Image
        preprocessed = Image.fromarray(binary)
        
        # Enhance contrast
        enhancer = ImageEnhance.Contrast(preprocessed)
        preprocessed = enhancer.enhance(1.5)
        
        return preprocessed
    
    def _deskew_image(self, image: np.ndarray) -> np.ndarray:
        """
        Deskew image by detecting and correcting rotation.
        
        Args:
            image: Grayscale image array
        
        Returns:
            Deskewed image array
        """
        # Detect edges
        edges = cv2.Canny(image, 50, 150, apertureSize=3)
        
        # Detect lines using Hough transform
        lines = cv2.HoughLines(edges, 1, np.pi / 180, 200)
        
        if lines is None:
            return image
        
        # Calculate average angle
        angles = []
        for rho, theta in lines[:, 0]:
            angle = np.degrees(theta) - 90
            if -45 < angle < 45:
                angles.append(angle)
        
        if not angles:
            return image
        
        median_angle = np.median(angles)
        
        # Rotate image to correct skew
        if abs(median_angle) > 0.5:
            (h, w) = image.shape[:2]
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, median_angle, 1.0)
            rotated = cv2.warpAffine(
                image,
                M,
                (w, h),
                flags=cv2.INTER_CUBIC,
                borderMode=cv2.BORDER_REPLICATE
            )
            return rotated
        
        return image
