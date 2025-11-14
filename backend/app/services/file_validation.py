"""
File Validation Service for HIPAA-compliant document upload.

Implements DOC-001: Comprehensive file validation including:
- File size limits
- Extension whitelist
- MIME type verification
- Content validation
- Security checks
- Audit logging

Author: DocOps (Backend)
Module: services
Session: 20251109-105829
Task: DOC-001
"""

import logging
from datetime import datetime
from typing import Optional, List
from pathlib import Path
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class FileValidationError(Exception):
    """Exception raised for file validation failures."""
    pass


class FileValidationResult(BaseModel):
    """
    Result of file validation.

    Attributes:
        is_valid: Whether file passed validation
        error: Error message if validation failed
        warnings: List of warning messages
        file_size: File size in bytes
        file_extension: File extension
        detected_mime_type: MIME type detected from content
        validation_timestamp: When validation occurred
    """
    is_valid: bool
    error: Optional[str] = None
    warnings: Optional[List[str]] = None
    file_size: Optional[int] = None
    file_extension: Optional[str] = None
    detected_mime_type: Optional[str] = None
    validation_timestamp: Optional[datetime] = None

    class Config:
        arbitrary_types_allowed = True


class FileValidationService:
    """
    File validation service for secure document uploads.

    Features:
    - File size validation
    - Extension whitelist
    - MIME type verification
    - Content structure validation
    - Security checks (malware detection placeholder)
    - HIPAA audit logging

    Default Settings (HIPAA-appropriate):
    - Max file size: 10 MB
    - Allowed extensions: .pdf, .jpg, .jpeg, .png
    - Allowed MIME types: application/pdf, image/jpeg, image/png
    """

    # Default configuration
    DEFAULT_MAX_SIZE_MB = 10
    DEFAULT_ALLOWED_EXTENSIONS = ['.pdf', '.jpg', '.jpeg', '.png']
    DEFAULT_ALLOWED_MIME_TYPES = [
        'application/pdf',
        'image/jpeg',
        'image/png'
    ]

    # File signatures (magic bytes)
    FILE_SIGNATURES = {
        'application/pdf': [b'%PDF-'],
        'image/jpeg': [b'\xFF\xD8\xFF'],
        'image/png': [b'\x89PNG\r\n\x1a\n'],
    }

    def __init__(
        self,
        max_file_size_mb: int = DEFAULT_MAX_SIZE_MB,
        allowed_extensions: Optional[List[str]] = None,
        allowed_mime_types: Optional[List[str]] = None
    ):
        """
        Initialize file validation service.

        Args:
            max_file_size_mb: Maximum file size in megabytes
            allowed_extensions: List of allowed file extensions (e.g., ['.pdf', '.jpg'])
            allowed_mime_types: List of allowed MIME types
        """
        self.max_file_size_mb = max_file_size_mb
        self.max_file_size_bytes = max_file_size_mb * 1024 * 1024

        self.allowed_extensions = allowed_extensions or self.DEFAULT_ALLOWED_EXTENSIONS
        self.allowed_mime_types = allowed_mime_types or self.DEFAULT_ALLOWED_MIME_TYPES

        # Normalize extensions to lowercase
        self.allowed_extensions = [ext.lower() for ext in self.allowed_extensions]

        logger.info(
            f"File validation service initialized: "
            f"max_size={max_file_size_mb}MB, "
            f"allowed_extensions={self.allowed_extensions}"
        )

    def validate_file_size(
        self,
        file_content: bytes,
        filename: str
    ) -> FileValidationResult:
        """
        Validate file size.

        Args:
            file_content: File content as bytes
            filename: Filename for error messages

        Returns:
            FileValidationResult
        """
        file_size = len(file_content)

        # Check if empty
        if file_size == 0:
            return FileValidationResult(
                is_valid=False,
                error=f"File '{filename}' is empty",
                file_size=file_size
            )

        # Check if exceeds limit
        if file_size > self.max_file_size_bytes:
            size_mb = file_size / (1024 * 1024)
            return FileValidationResult(
                is_valid=False,
                error=(
                    f"File '{filename}' exceeds maximum size limit. "
                    f"Size: {size_mb:.2f}MB, Limit: {self.max_file_size_mb}MB"
                ),
                file_size=file_size
            )

        return FileValidationResult(
            is_valid=True,
            file_size=file_size
        )

    def validate_file_extension(self, filename: str) -> FileValidationResult:
        """
        Validate file extension against whitelist.

        Args:
            filename: Filename to validate

        Returns:
            FileValidationResult
        """
        # Extract extension
        file_path = Path(filename)
        extension = file_path.suffix.lower()

        # Check if has extension
        if not extension:
            return FileValidationResult(
                is_valid=False,
                error=f"File '{filename}' has no extension",
                file_extension=extension
            )

        # Check if allowed
        if extension not in self.allowed_extensions:
            return FileValidationResult(
                is_valid=False,
                error=(
                    f"File extension '{extension}' is not allowed. "
                    f"Allowed extensions: {', '.join(self.allowed_extensions)}"
                ),
                file_extension=extension
            )

        return FileValidationResult(
            is_valid=True,
            file_extension=extension
        )

    def validate_mime_type(
        self,
        file_content: bytes,
        filename: str
    ) -> FileValidationResult:
        """
        Validate MIME type from file content.

        Args:
            file_content: File content as bytes
            filename: Filename for context

        Returns:
            FileValidationResult
        """
        try:
            # Detect MIME type from content
            detected_mime = self._detect_mime_type(file_content)

            # Check if allowed
            if detected_mime not in self.allowed_mime_types:
                return FileValidationResult(
                    is_valid=False,
                    error=(
                        f"File type not allowed. Detected: {detected_mime}, "
                        f"Allowed: {', '.join(self.allowed_mime_types)}"
                    ),
                    detected_mime_type=detected_mime
                )

            # Check if matches extension
            extension = Path(filename).suffix.lower()
            expected_mime = self._extension_to_mime(extension)

            warnings = []
            if expected_mime and detected_mime != expected_mime:
                warnings.append(
                    f"MIME type mismatch: file extension suggests {expected_mime} "
                    f"but content is {detected_mime}"
                )

            return FileValidationResult(
                is_valid=True,
                detected_mime_type=detected_mime,
                warnings=warnings if warnings else None
            )

        except Exception as e:
            logger.error(f"Error detecting MIME type: {e}", exc_info=True)
            return FileValidationResult(
                is_valid=False,
                error=f"Failed to detect file type: {str(e)}"
            )

    def validate_content(
        self,
        file_content: bytes,
        filename: str,
        mime_type: str
    ) -> FileValidationResult:
        """
        Validate file content structure.

        Args:
            file_content: File content as bytes
            filename: Filename
            mime_type: Detected MIME type

        Returns:
            FileValidationResult
        """
        try:
            if mime_type == 'application/pdf':
                return self._validate_pdf_content(file_content, filename)
            elif mime_type in ['image/jpeg', 'image/png']:
                return self._validate_image_content(file_content, filename, mime_type)
            else:
                # No specific validation for this type
                return FileValidationResult(is_valid=True)

        except Exception as e:
            logger.error(f"Error validating content: {e}", exc_info=True)
            return FileValidationResult(
                is_valid=False,
                error=f"Content validation failed: {str(e)}"
            )

    def _validate_pdf_content(
        self,
        file_content: bytes,
        filename: str
    ) -> FileValidationResult:
        """Validate PDF file structure."""
        # Check PDF header
        if not file_content.startswith(b'%PDF-'):
            return FileValidationResult(
                is_valid=False,
                error=f"File '{filename}' is not a valid PDF (missing PDF header)"
            )

        # Check for EOF marker (should be present in valid PDFs)
        # Note: Some PDFs might not have it at the very end
        if b'%%EOF' not in file_content:
            warnings = ["PDF file missing EOF marker (might be corrupted)"]
            return FileValidationResult(
                is_valid=True,
                warnings=warnings
            )

        return FileValidationResult(is_valid=True)

    def _validate_image_content(
        self,
        file_content: bytes,
        filename: str,
        mime_type: str
    ) -> FileValidationResult:
        """Validate image file structure."""
        if mime_type == 'image/jpeg':
            # JPEG starts with FFD8FF and ends with FFD9
            if not file_content.startswith(b'\xFF\xD8\xFF'):
                return FileValidationResult(
                    is_valid=False,
                    error=f"File '{filename}' is not a valid JPEG (invalid header)"
                )

        elif mime_type == 'image/png':
            # PNG signature
            if not file_content.startswith(b'\x89PNG\r\n\x1a\n'):
                return FileValidationResult(
                    is_valid=False,
                    error=f"File '{filename}' is not a valid PNG (invalid signature)"
                )

        return FileValidationResult(is_valid=True)

    def scan_for_malware(
        self,
        file_content: bytes,
        filename: str
    ) -> FileValidationResult:
        """
        Scan file for malware (placeholder for ClamAV integration).

        In production, this would integrate with ClamAV or similar antivirus.
        For now, returns a warning that scanning is not implemented.

        Args:
            file_content: File content as bytes
            filename: Filename

        Returns:
            FileValidationResult
        """
        # TODO: Integrate with ClamAV for production
        # For now, just warn that scanning is not implemented
        return FileValidationResult(
            is_valid=True,
            warnings=["Malware scanning not implemented (integrate ClamAV for production)"]
        )

    def validate_file(
        self,
        file_content: bytes,
        filename: str,
        user_id: Optional[str] = None
    ) -> FileValidationResult:
        """
        Comprehensive file validation (all checks).

        Args:
            file_content: File content as bytes
            filename: Filename
            user_id: User ID for audit logging

        Returns:
            FileValidationResult with all validation results
        """
        validation_timestamp = datetime.utcnow()

        logger.info(
            f"File validation started: filename={filename}, "
            f"size={len(file_content)} bytes, user={user_id}"
        )

        errors = []
        warnings = []
        detected_mime = None
        file_extension = None

        # 1. Validate size
        size_result = self.validate_file_size(file_content, filename)
        if not size_result.is_valid:
            errors.append(size_result.error)

        # 2. Validate extension
        ext_result = self.validate_file_extension(filename)
        file_extension = ext_result.file_extension
        if not ext_result.is_valid:
            errors.append(ext_result.error)

        # 3. Validate MIME type
        if not errors:  # Only if size/extension are valid
            mime_result = self.validate_mime_type(file_content, filename)
            detected_mime = mime_result.detected_mime_type

            if not mime_result.is_valid:
                errors.append(mime_result.error)
            if mime_result.warnings:
                warnings.extend(mime_result.warnings)

            # 4. Validate content structure
            if detected_mime:
                content_result = self.validate_content(
                    file_content, filename, detected_mime
                )
                if not content_result.is_valid:
                    errors.append(content_result.error)
                if content_result.warnings:
                    warnings.extend(content_result.warnings)

        # 5. Malware scan (placeholder)
        malware_result = self.scan_for_malware(file_content, filename)
        if malware_result.warnings:
            warnings.extend(malware_result.warnings)

        # Combine results
        is_valid = len(errors) == 0

        if is_valid:
            logger.info(
                f"File validation passed: filename={filename}, "
                f"mime_type={detected_mime}, user={user_id}"
            )
        else:
            logger.warning(
                f"File validation failed: filename={filename}, "
                f"errors={errors}, user={user_id}"
            )

        return FileValidationResult(
            is_valid=is_valid,
            error="; ".join(errors) if errors else None,
            warnings=warnings if warnings else None,
            file_size=len(file_content),
            file_extension=file_extension,
            detected_mime_type=detected_mime,
            validation_timestamp=validation_timestamp
        )

    def _detect_mime_type(self, file_content: bytes) -> str:
        """
        Detect MIME type from file content using magic bytes.

        Args:
            file_content: File content as bytes

        Returns:
            MIME type string
        """
        # Check magic bytes signatures
        for mime_type, signatures in self.FILE_SIGNATURES.items():
            for signature in signatures:
                if file_content.startswith(signature):
                    return mime_type

        # Fallback to generic detection
        # In production, use python-magic library
        return 'application/octet-stream'

    def _extension_to_mime(self, extension: str) -> Optional[str]:
        """
        Convert file extension to expected MIME type.

        Args:
            extension: File extension (e.g., '.pdf')

        Returns:
            Expected MIME type or None
        """
        mime_map = {
            '.pdf': 'application/pdf',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png'
        }
        return mime_map.get(extension.lower())
