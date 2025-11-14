"""
Document type detection based on filename patterns and heuristics.

This module performs FAST document type detection BEFORE calling the LLM,
allowing us to use type-specific prompts and improve accuracy.

Author: Claude Code
Created: 2025-11-06
"""

import re
from typing import Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class DocumentType:
    """Document type constants."""
    CME = "cme"
    LICENSE = "license"
    DEA = "dea"
    CONTROLLED_SUBSTANCE = "controlled_substance"
    BOARD_CERT = "board_certification"
    TRAINING = "training"
    PHOTO = "photo"
    DRIVERS_LICENSE = "drivers_license"
    OTHER = "other"


class DocumentTypeDetector:
    """
    Fast document type detection based on filename patterns.

    This runs BEFORE LLM parsing to select appropriate prompts.
    """

    # Filename patterns (case-insensitive)
    PATTERNS = {
        DocumentType.DEA: [
            r'dea',
            r'drug\s*enforcement',
            r'controlled\s*substance\s*registration',
        ],
        DocumentType.LICENSE: [
            r'medical\s*license',
            r'physician\s*license',
            r'state\s*license',
            r'board\s*of\s*medicine',
        ],
        DocumentType.CONTROLLED_SUBSTANCE: [
            r'controlled\s*substance',
            r'cds\s*certificate',
            r'bndd',  # Bureau of Narcotics and Dangerous Drugs
        ],
        DocumentType.BOARD_CERT: [
            r'board\s*cert',
            r'diplomate',
            r'abim',  # American Board of Internal Medicine
            r'abfm',  # American Board of Family Medicine
            r'fellowship',
        ],
        DocumentType.TRAINING: [
            r'residency',
            r'internship',
            r'fellowship',
            r'medical\s*school',
            r'completion\s*certificate',
        ],
        DocumentType.CME: [
            r'cme',
            r'continuing\s*medical\s*education',
            r'credit',
            r'acp\s*online',  # American College of Physicians
        ],
        DocumentType.PHOTO: [
            r'photo',
            r'image',
            r'picture',
            r'headshot',
        ],
        DocumentType.DRIVERS_LICENSE: [
            r'driver',
            r'dmv',
            r'identification',
        ],
    }

    def detect(self, filename: str, file_size: Optional[int] = None) -> Tuple[str, float]:
        """
        Detect document type from filename.

        Args:
            filename: Name of the file
            file_size: Optional file size in bytes (for photo detection)

        Returns:
            Tuple of (document_type, confidence_score)
            - document_type: One of DocumentType constants
            - confidence_score: Float between 0.0 and 1.0
        """
        filename_lower = filename.lower()

        # Check each document type's patterns
        for doc_type, patterns in self.PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, filename_lower):
                    # Calculate confidence based on pattern specificity
                    confidence = self._calculate_confidence(pattern, filename_lower)
                    logger.info(f"Detected document type '{doc_type}' with {confidence:.0%} confidence from filename: {filename}")
                    return doc_type, confidence

        # No pattern matched
        logger.info(f"Could not detect document type from filename: {filename}")
        return DocumentType.OTHER, 0.5

    def _calculate_confidence(self, pattern: str, filename: str) -> float:
        """
        Calculate confidence score based on pattern match quality.

        More specific patterns = higher confidence.
        """
        # Exact matches have higher confidence
        if pattern.replace(r'\s*', ' ') in filename:
            return 0.95

        # Regex matches have medium confidence
        return 0.8

    def detect_if_photo(self, filename: str, file_size: int, width: Optional[int] = None, height: Optional[int] = None) -> bool:
        """
        Detect if file is a photo/screenshot rather than a scanned document.

        Args:
            filename: Name of the file
            file_size: File size in bytes
            width: Optional image width in pixels
            height: Optional image height in pixels

        Returns:
            True if likely a photo/screenshot, False if likely a document scan
        """
        # Check filename patterns
        filename_lower = filename.lower()
        photo_keywords = ['photo', 'image', 'picture', 'screenshot', 'img_', 'pic_']
        if any(keyword in filename_lower for keyword in photo_keywords):
            return True

        # Check file size (photos from phones are typically very large)
        if file_size > 3_000_000:  # > 3MB likely a photo
            logger.info(f"File size {file_size:,} bytes suggests photo/screenshot")
            return True

        # Check dimensions (high resolution = photo)
        if width and height:
            if width > 3000 or height > 3000:
                logger.info(f"Dimensions {width}x{height} suggest photo from phone camera")
                return True

        return False


# Global instance
detector = DocumentTypeDetector()


def detect_document_type(filename: str, file_size: Optional[int] = None) -> Tuple[str, float]:
    """
    Convenience function to detect document type.

    Args:
        filename: Name of the file
        file_size: Optional file size in bytes

    Returns:
        Tuple of (document_type, confidence_score)
    """
    return detector.detect(filename, file_size)


def is_photo(filename: str, file_size: int, width: Optional[int] = None, height: Optional[int] = None) -> bool:
    """
    Convenience function to check if file is a photo.

    Args:
        filename: Name of the file
        file_size: File size in bytes
        width: Optional image width in pixels
        height: Optional image height in pixels

    Returns:
        True if likely a photo, False otherwise
    """
    return detector.detect_if_photo(filename, file_size, width, height)
