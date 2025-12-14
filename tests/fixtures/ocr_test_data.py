"""Test fixtures and ground truth data for OCR accuracy testing"""

from typing import Dict, List
from PIL import Image, ImageDraw, ImageFont
import io


class OCRTestFixtures:
    """
    Test fixtures for OCR accuracy testing.
    Requirement 1.1: Test OCR accuracy against ground truth (target >95%)
    """
    
    # Ground truth text samples for different document types
    DEED_SAMPLE_TEXT = """WARRANTY DEED

KNOW ALL MEN BY THESE PRESENTS, that John Smith and Mary Smith, husband and wife,
of the County of Cook, State of Illinois, hereinafter called the Grantor,
for and in consideration of the sum of Two Hundred Fifty Thousand Dollars ($250,000.00),
in hand paid by Robert Johnson and Sarah Johnson, husband and wife,
of the County of Cook, State of Illinois, hereinafter called the Grantee,
the receipt whereof is hereby acknowledged, does hereby grant, bargain, sell and convey
unto the said Grantee, their heirs and assigns forever, the following described real estate,
situated in the County of Cook, State of Illinois, to wit:

LOT 15 IN BLOCK 3 OF OAKWOOD SUBDIVISION, BEING A SUBDIVISION OF THE WEST HALF
OF THE NORTHWEST QUARTER OF SECTION 12, TOWNSHIP 38 NORTH, RANGE 14 EAST
OF THE THIRD PRINCIPAL MERIDIAN, IN COOK COUNTY, ILLINOIS.

Commonly known as: 123 Oak Street, Chicago, Illinois 60601

TO HAVE AND TO HOLD the same, together with all and singular the tenements,
hereditaments and appurtenances thereunto belonging, or in anywise appertaining,
unto the said Grantee, their heirs and assigns forever.

Dated this 15th day of March, 2023.

John Smith
Mary Smith"""

    MORTGAGE_SAMPLE_TEXT = """MORTGAGE

THIS MORTGAGE, made this 20th day of April, 2023, between
Michael Brown and Jennifer Brown, husband and wife,
hereinafter called Mortgagor, and First National Bank,
a banking corporation, hereinafter called Mortgagee.

WITNESSETH: That Mortgagor, in consideration of the sum of
Three Hundred Thousand Dollars ($300,000.00) loaned to Mortgagor
by Mortgagee, the receipt whereof is hereby acknowledged,
does hereby mortgage and warrant unto Mortgagee the following
described real estate, situated in the County of DuPage,
State of Illinois:

LOT 8 IN BLOCK 2 OF RIVERSIDE ESTATES, BEING A SUBDIVISION
IN THE SOUTHEAST QUARTER OF SECTION 25, TOWNSHIP 39 NORTH,
RANGE 11 EAST OF THE THIRD PRINCIPAL MERIDIAN, IN DUPAGE COUNTY, ILLINOIS.

Commonly known as: 456 River Road, Naperville, Illinois 60540

This mortgage is given to secure payment of a promissory note
of even date herewith in the principal sum of $300,000.00,
payable in monthly installments of $1,800.00 or more,
including interest at the rate of 4.5% per annum.

Michael Brown
Jennifer Brown"""

    LIEN_SAMPLE_TEXT = """NOTICE OF LIEN

STATE OF ILLINOIS
COUNTY OF LAKE

KNOW ALL MEN BY THESE PRESENTS that ABC Construction Company,
a corporation organized under the laws of Illinois,
hereby claims a lien upon the following described property:

LOT 22 IN BLOCK 5 OF LAKESIDE ADDITION, BEING A SUBDIVISION
OF PART OF THE NORTHEAST QUARTER OF SECTION 8, TOWNSHIP 45 NORTH,
RANGE 10 EAST OF THE THIRD PRINCIPAL MERIDIAN, IN LAKE COUNTY, ILLINOIS.

Commonly known as: 789 Lake Avenue, Waukegan, Illinois 60085

Owner: David Wilson and Lisa Wilson

Amount of Lien: Fifty Thousand Dollars ($50,000.00)

For labor and materials furnished for the construction and improvement
of said premises between January 1, 2023 and March 31, 2023.

Dated: April 10, 2023

ABC Construction Company
By: Thomas Anderson, President"""

    HANDWRITTEN_SAMPLE_TEXT = """This deed made between James Miller and Susan Miller
to convey property located at 321 Elm Street
for the sum of $175,000
dated June 5, 2023"""

    @staticmethod
    def create_machine_printed_image(
        text: str,
        width: int = 800,
        height: int = 1000,
        font_size: int = 14
    ) -> Image.Image:
        """
        Create a machine-printed document image for testing.
        
        Args:
            text: Text to render
            width: Image width
            height: Image height
            font_size: Font size
        
        Returns:
            PIL Image with rendered text
        """
        # Create white background
        image = Image.new('RGB', (width, height), color='white')
        draw = ImageDraw.Draw(image)
        
        # Try to use a standard font, fallback to default
        try:
            font = ImageFont.truetype("arial.ttf", font_size)
        except:
            font = ImageFont.load_default()
        
        # Draw text
        margin = 50
        y_position = margin
        
        for line in text.split('\n'):
            if line.strip():
                draw.text((margin, y_position), line, fill='black', font=font)
                y_position += font_size + 4
        
        return image
    
    @staticmethod
    def create_scanned_image(
        text: str,
        width: int = 800,
        height: int = 1000,
        noise_level: float = 0.02
    ) -> Image.Image:
        """
        Create a scanned document image with noise for testing.
        
        Args:
            text: Text to render
            width: Image width
            height: Image height
            noise_level: Amount of noise to add (0.0 to 1.0)
        
        Returns:
            PIL Image with rendered text and noise
        """
        import numpy as np
        
        # Create base image
        image = OCRTestFixtures.create_machine_printed_image(text, width, height)
        
        # Convert to numpy array
        img_array = np.array(image)
        
        # Add noise
        noise = np.random.normal(0, 255 * noise_level, img_array.shape)
        noisy_image = np.clip(img_array + noise, 0, 255).astype(np.uint8)
        
        # Convert back to PIL Image
        return Image.fromarray(noisy_image)
    
    @staticmethod
    def create_low_quality_scan(
        text: str,
        width: int = 800,
        height: int = 1000
    ) -> Image.Image:
        """
        Create a low-quality scanned document for testing.
        
        Args:
            text: Text to render
            width: Image width
            height: Image height
        
        Returns:
            PIL Image with low quality
        """
        # Create base image
        image = OCRTestFixtures.create_machine_printed_image(text, width, height)
        
        # Reduce quality by resizing down and back up
        small_size = (width // 2, height // 2)
        image = image.resize(small_size, Image.Resampling.BILINEAR)
        image = image.resize((width, height), Image.Resampling.BILINEAR)
        
        # Add slight blur
        from PIL import ImageFilter
        image = image.filter(ImageFilter.GaussianBlur(radius=1))
        
        return image
    
    @staticmethod
    def get_test_cases() -> List[Dict]:
        """
        Get list of test cases with ground truth.
        
        Returns:
            List of test case dictionaries
        """
        return [
            {
                'name': 'deed_machine_printed',
                'text': OCRTestFixtures.DEED_SAMPLE_TEXT,
                'image_type': 'machine_printed',
                'expected_confidence': 0.95,
                'document_type': 'deed'
            },
            {
                'name': 'mortgage_machine_printed',
                'text': OCRTestFixtures.MORTGAGE_SAMPLE_TEXT,
                'image_type': 'machine_printed',
                'expected_confidence': 0.95,
                'document_type': 'mortgage'
            },
            {
                'name': 'lien_machine_printed',
                'text': OCRTestFixtures.LIEN_SAMPLE_TEXT,
                'image_type': 'machine_printed',
                'expected_confidence': 0.95,
                'document_type': 'lien'
            },
            {
                'name': 'deed_scanned',
                'text': OCRTestFixtures.DEED_SAMPLE_TEXT,
                'image_type': 'scanned',
                'expected_confidence': 0.85,
                'document_type': 'deed'
            },
            {
                'name': 'mortgage_low_quality',
                'text': OCRTestFixtures.MORTGAGE_SAMPLE_TEXT,
                'image_type': 'low_quality',
                'expected_confidence': 0.75,
                'document_type': 'mortgage'
            }
        ]
    
    @staticmethod
    def calculate_accuracy(ground_truth: str, extracted_text: str) -> float:
        """
        Calculate OCR accuracy by comparing extracted text to ground truth.
        Uses character-level accuracy.
        
        Args:
            ground_truth: Expected text
            extracted_text: OCR extracted text
        
        Returns:
            Accuracy score (0.0 to 1.0)
        """
        # Normalize texts
        gt_normalized = ''.join(ground_truth.split()).lower()
        extracted_normalized = ''.join(extracted_text.split()).lower()
        
        # Calculate Levenshtein distance
        distance = OCRTestFixtures._levenshtein_distance(
            gt_normalized,
            extracted_normalized
        )
        
        # Calculate accuracy
        max_length = max(len(gt_normalized), len(extracted_normalized))
        if max_length == 0:
            return 1.0
        
        accuracy = 1.0 - (distance / max_length)
        return max(0.0, accuracy)
    
    @staticmethod
    def _levenshtein_distance(s1: str, s2: str) -> int:
        """
        Calculate Levenshtein distance between two strings.
        
        Args:
            s1: First string
            s2: Second string
        
        Returns:
            Edit distance
        """
        if len(s1) < len(s2):
            return OCRTestFixtures._levenshtein_distance(s2, s1)
        
        if len(s2) == 0:
            return len(s1)
        
        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                # Cost of insertions, deletions, or substitutions
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        
        return previous_row[-1]
    
    @staticmethod
    def calculate_word_accuracy(ground_truth: str, extracted_text: str) -> float:
        """
        Calculate word-level accuracy.
        
        Args:
            ground_truth: Expected text
            extracted_text: OCR extracted text
        
        Returns:
            Word accuracy score (0.0 to 1.0)
        """
        gt_words = set(ground_truth.lower().split())
        extracted_words = set(extracted_text.lower().split())
        
        if not gt_words:
            return 1.0
        
        correct_words = gt_words.intersection(extracted_words)
        accuracy = len(correct_words) / len(gt_words)
        
        return accuracy
