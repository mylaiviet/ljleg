"""
File storage service for document uploads.

Supports both local file system storage and S3 storage.
Uses local storage by default for MVP, with S3-ready architecture.

Author: Claude Code
Module: documents
Session: 20251108-145817
"""

import os
import uuid
import shutil
from pathlib import Path
from typing import Optional, BinaryIO
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Import S3 storage service (lazy import to avoid circular dependency)
def _get_s3_storage():
    """Lazy import of S3 storage service."""
    from app.services.s3_storage import get_s3_storage_service
    return get_s3_storage_service()


class FileStorageService:
    """
    File storage service for uploaded documents.

    Supports:
    - Local file system storage (default for MVP)
    - S3 storage (future enhancement)
    - Unique filename generation
    - File retrieval and deletion
    - HIPAA-compliant file handling
    """

    def __init__(
        self,
        storage_type: str = "local",
        local_storage_path: str = "./uploads",
        s3_bucket: Optional[str] = None,
        s3_region: Optional[str] = None
    ):
        """
        Initialize file storage service.

        Args:
            storage_type: Storage type ("local" or "s3")
            local_storage_path: Path for local file storage
            s3_bucket: S3 bucket name (if using S3)
            s3_region: S3 region (if using S3)
        """
        self.storage_type = storage_type
        self.local_storage_path = Path(local_storage_path)
        self.s3_bucket = s3_bucket
        self.s3_region = s3_region

        # Initialize storage
        if self.storage_type == "local":
            self._init_local_storage()
        elif self.storage_type == "s3":
            self._init_s3_storage()
        else:
            raise ValueError(f"Unsupported storage type: {storage_type}")

    def _init_local_storage(self) -> None:
        """Initialize local file storage."""
        try:
            # Create uploads directory if it doesn't exist
            self.local_storage_path.mkdir(parents=True, exist_ok=True)

            # Create subdirectories by year/month for organization
            # This will be created on-demand in save_file()

            logger.info(f"Local file storage initialized at: {self.local_storage_path}")
        except Exception as e:
            logger.error(f"Failed to initialize local storage: {e}")
            raise

    def _init_s3_storage(self) -> None:
        """Initialize S3 storage."""
        # S3 storage service will be initialized lazily when needed
        # Validate that S3 bucket is configured
        if not self.s3_bucket:
            raise ValueError("S3 bucket name is required for S3 storage type")

        logger.info(f"S3 storage initialized: bucket={self.s3_bucket}, region={self.s3_region}")

    def generate_unique_filename(self, original_filename: str) -> str:
        """
        Generate a unique filename for storage.

        Args:
            original_filename: Original filename from upload

        Returns:
            Unique filename with timestamp and UUID

        Example:
            "license.pdf" -> "20251108_a1b2c3d4-5e6f-7g8h-9i0j-k1l2m3n4o5p6_license.pdf"
        """
        # Extract file extension
        file_ext = Path(original_filename).suffix.lower()

        # Generate timestamp (YYYYMMDD format)
        timestamp = datetime.utcnow().strftime("%Y%m%d")

        # Generate UUID (short version - first 8 chars)
        unique_id = str(uuid.uuid4())[:8]

        # Create unique filename
        # Format: YYYYMMDD_UUID_originalname.ext
        base_name = Path(original_filename).stem[:50]  # Limit base name length
        unique_filename = f"{timestamp}_{unique_id}_{base_name}{file_ext}"

        return unique_filename

    def _get_storage_path(self, filename: str) -> Path:
        """
        Get full storage path for a file (organized by year/month).

        Args:
            filename: Filename to store

        Returns:
            Full path including year/month subdirectories
        """
        # Organize by year/month for better file management
        year_month = datetime.utcnow().strftime("%Y/%m")
        storage_dir = self.local_storage_path / year_month

        # Create directory if it doesn't exist
        storage_dir.mkdir(parents=True, exist_ok=True)

        return storage_dir / filename

    def save_file(
        self,
        file_content: bytes,
        original_filename: str,
        user_id: str
    ) -> tuple[str, str]:
        """
        Save file to storage.

        Args:
            file_content: File content as bytes
            original_filename: Original filename from upload
            user_id: User ID (for logging and potential user-specific storage)

        Returns:
            Tuple of (stored_filename, file_path)

        Raises:
            IOError: If file save fails
        """
        if self.storage_type == "local":
            return self._save_file_local(file_content, original_filename, user_id)
        elif self.storage_type == "s3":
            return self._save_file_s3(file_content, original_filename, user_id)
        else:
            raise ValueError(f"Unsupported storage type: {self.storage_type}")

    def _save_file_local(
        self,
        file_content: bytes,
        original_filename: str,
        user_id: str
    ) -> tuple[str, str]:
        """Save file to local storage."""
        try:
            # Generate unique filename
            unique_filename = self.generate_unique_filename(original_filename)

            # Get full storage path (with year/month subdirectories)
            full_path = self._get_storage_path(unique_filename)

            # Write file
            full_path.write_bytes(file_content)

            # Calculate relative path from storage root
            relative_path = str(full_path.relative_to(self.local_storage_path))

            logger.info(
                f"File saved successfully: {unique_filename} "
                f"(size: {len(file_content)} bytes, user: {user_id})"
            )

            return unique_filename, relative_path

        except Exception as e:
            logger.error(f"Failed to save file locally: {e}")
            raise IOError(f"Failed to save file: {e}")

    def _save_file_s3(
        self,
        file_content: bytes,
        original_filename: str,
        user_id: str
    ) -> tuple[str, str]:
        """Save file to S3 storage."""
        s3_storage = _get_s3_storage()

        # Upload to S3 (S3 service handles unique filename generation and path)
        stored_filename, s3_key = s3_storage.upload_file(
            file_content=file_content,
            original_filename=original_filename,
            user_id=user_id,
            metadata={
                "data_classification": "phi",
                "upload_method": "file_storage_service"
            }
        )

        logger.info(
            f"File saved to S3: {stored_filename} "
            f"(size: {len(file_content)} bytes, user: {user_id})"
        )

        return stored_filename, s3_key

    def get_file(self, file_path: str) -> bytes:
        """
        Retrieve file from storage.

        Args:
            file_path: File path (relative for local, S3 key for S3)

        Returns:
            File content as bytes

        Raises:
            FileNotFoundError: If file doesn't exist
            IOError: If file read fails
        """
        if self.storage_type == "local":
            return self._get_file_local(file_path)
        elif self.storage_type == "s3":
            return self._get_file_s3(file_path)
        else:
            raise ValueError(f"Unsupported storage type: {self.storage_type}")

    def _get_file_local(self, file_path: str) -> bytes:
        """Retrieve file from local storage."""
        try:
            full_path = self.local_storage_path / file_path

            if not full_path.exists():
                raise FileNotFoundError(f"File not found: {file_path}")

            return full_path.read_bytes()

        except FileNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Failed to retrieve file from local storage: {e}")
            raise IOError(f"Failed to retrieve file: {e}")

    def _get_file_s3(self, file_path: str) -> bytes:
        """Retrieve file from S3 storage."""
        s3_storage = _get_s3_storage()

        # Download from S3 using S3 key
        file_content = s3_storage.download_file(s3_key=file_path)

        logger.info(f"File retrieved from S3: {file_path}")

        return file_content

    def delete_file(self, file_path: str) -> bool:
        """
        Delete file from storage.

        Args:
            file_path: File path (relative for local, S3 key for S3)

        Returns:
            True if deleted successfully, False otherwise
        """
        if self.storage_type == "local":
            return self._delete_file_local(file_path)
        elif self.storage_type == "s3":
            return self._delete_file_s3(file_path)
        else:
            raise ValueError(f"Unsupported storage type: {self.storage_type}")

    def _delete_file_local(self, file_path: str) -> bool:
        """Delete file from local storage."""
        try:
            full_path = self.local_storage_path / file_path

            if full_path.exists():
                full_path.unlink()
                logger.info(f"File deleted successfully: {file_path}")
                return True
            else:
                logger.warning(f"File not found for deletion: {file_path}")
                return False

        except Exception as e:
            logger.error(f"Failed to delete file from local storage: {e}")
            return False

    def _delete_file_s3(self, file_path: str) -> bool:
        """Delete file from S3 storage."""
        s3_storage = _get_s3_storage()

        # Delete from S3 using S3 key
        success = s3_storage.delete_file(s3_key=file_path)

        if success:
            logger.info(f"File deleted from S3: {file_path}")
        else:
            logger.warning(f"File not found in S3 for deletion: {file_path}")

        return success

    def get_file_url(self, file_path: str, expiration: int = 3600) -> str:
        """
        Get URL for accessing file.

        Args:
            file_path: File path
            expiration: URL expiration time in seconds (S3 only, default 1 hour)

        Returns:
            File URL (local path for local storage, S3 pre-signed URL for S3)
        """
        if self.storage_type == "local":
            # For local storage, return the file path
            # In production with a web server, this could be a URL
            return f"/api/documents/files/{file_path}"
        elif self.storage_type == "s3":
            # Generate S3 pre-signed URL
            s3_storage = _get_s3_storage()
            presigned_url = s3_storage.generate_presigned_url(
                s3_key=file_path,
                expiration=expiration,
                http_method="GET"
            )

            logger.info(f"Generated pre-signed URL for file: {file_path}")

            return presigned_url
        else:
            raise ValueError(f"Unsupported storage type: {self.storage_type}")


# Singleton instance
_file_storage_service: Optional[FileStorageService] = None


def get_file_storage_service() -> FileStorageService:
    """
    Get file storage service singleton.

    Returns:
        FileStorageService instance
    """
    global _file_storage_service

    if _file_storage_service is None:
        # Initialize from environment variables
        storage_type = os.getenv("FILE_STORAGE_TYPE", "local")
        local_path = os.getenv("FILE_STORAGE_LOCAL_PATH", "./uploads")
        s3_bucket = os.getenv("FILE_STORAGE_S3_BUCKET")
        s3_region = os.getenv("FILE_STORAGE_S3_REGION", "us-east-1")

        _file_storage_service = FileStorageService(
            storage_type=storage_type,
            local_storage_path=local_path,
            s3_bucket=s3_bucket,
            s3_region=s3_region
        )

    return _file_storage_service
