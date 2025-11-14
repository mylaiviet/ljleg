"""
AWS S3 File Storage Service for HIPAA-compliant document storage.

Implements DOC-001: Document Upload & Storage with:
- Server-side encryption (AES256 or KMS)
- Bucket versioning for audit trail
- Pre-signed URLs for secure access
- Organized file structure by user and date
- Comprehensive error handling
- HIPAA compliance features

Author: DocOps (Backend)
Module: services
Session: 20251109-105829
Task: DOC-001
"""

import os
import uuid
import logging
from datetime import datetime
from typing import Optional, Dict, Tuple
from pathlib import Path

import boto3
from botocore.exceptions import ClientError, BotoCoreError
from botocore.config import Config

logger = logging.getLogger(__name__)


class S3StorageService:
    """
    AWS S3 storage service for HIPAA-compliant document management.

    Features:
    - Automatic server-side encryption
    - Versioning for audit trail
    - Pre-signed URLs for secure downloads
    - File organization by user and date
    - Comprehensive audit logging
    - Error handling and retry logic

    HIPAA Compliance:
    - Encryption at rest (SSE-S3 or SSE-KMS)
    - Versioning enabled (preserve all file versions)
    - Access logging for audit trail
    - Metadata tagging for data classification
    """

    # Valid AWS regions
    VALID_REGIONS = [
        "us-east-1", "us-east-2", "us-west-1", "us-west-2",
        "eu-west-1", "eu-west-2", "eu-central-1",
        "ap-southeast-1", "ap-southeast-2", "ap-northeast-1"
    ]

    def __init__(
        self,
        bucket_name: str,
        region: str = "us-east-1",
        enable_versioning: bool = True,
        encryption_type: str = "AES256",
        create_bucket_if_not_exists: bool = False,
        aws_access_key_id: Optional[str] = None,
        aws_secret_access_key: Optional[str] = None
    ):
        """
        Initialize S3 storage service.

        Args:
            bucket_name: S3 bucket name
            region: AWS region
            enable_versioning: Enable bucket versioning (HIPAA requirement)
            encryption_type: Encryption type (AES256 or aws:kms)
            create_bucket_if_not_exists: Create bucket if it doesn't exist
            aws_access_key_id: AWS access key (optional, uses env vars if not provided)
            aws_secret_access_key: AWS secret key (optional, uses env vars if not provided)

        Raises:
            ValueError: If configuration is invalid
        """
        self.bucket_name = bucket_name
        self.region = region
        self.enable_versioning = enable_versioning
        self.encryption_type = encryption_type

        # Validate region
        if region not in self.VALID_REGIONS:
            raise ValueError(
                f"Invalid AWS region: {region}. "
                f"Valid regions: {', '.join(self.VALID_REGIONS)}"
            )

        # Configure boto3 with retry logic
        config = Config(
            region_name=region,
            retries={
                'max_attempts': 3,
                'mode': 'adaptive'
            },
            signature_version='s3v4'
        )

        # Initialize S3 client
        self.s3_client = boto3.client(
            's3',
            config=config,
            aws_access_key_id=aws_access_key_id or os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=aws_secret_access_key or os.getenv('AWS_SECRET_ACCESS_KEY')
        )

        # Initialize or validate bucket
        if create_bucket_if_not_exists:
            self._create_bucket_if_not_exists()
        else:
            self._validate_bucket_exists()

        # Configure HIPAA compliance features
        if enable_versioning:
            self._enable_bucket_versioning()

        logger.info(
            f"S3 storage service initialized: bucket={bucket_name}, "
            f"region={region}, encryption={encryption_type}"
        )

    def _validate_bucket_exists(self) -> None:
        """
        Validate that bucket exists.

        Raises:
            ValueError: If bucket doesn't exist
        """
        try:
            self.s3_client.head_bucket(Bucket=self.bucket_name)
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', '')
            if error_code == '404':
                raise ValueError(
                    f"Bucket {self.bucket_name} does not exist. "
                    f"Set create_bucket_if_not_exists=True to create it."
                )
            else:
                raise ValueError(f"Failed to validate bucket: {e}")

    def _create_bucket_if_not_exists(self) -> None:
        """Create S3 bucket if it doesn't exist."""
        try:
            # Check if bucket exists
            self.s3_client.head_bucket(Bucket=self.bucket_name)
            logger.info(f"Bucket {self.bucket_name} already exists")
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', '')
            if error_code == '404':
                # Bucket doesn't exist, create it
                try:
                    if self.region == 'us-east-1':
                        # us-east-1 doesn't need LocationConstraint
                        self.s3_client.create_bucket(Bucket=self.bucket_name)
                    else:
                        self.s3_client.create_bucket(
                            Bucket=self.bucket_name,
                            CreateBucketConfiguration={
                                'LocationConstraint': self.region
                            }
                        )

                    logger.info(f"Created S3 bucket: {self.bucket_name}")

                    # Enable encryption
                    self._enable_bucket_encryption()

                except ClientError as create_error:
                    raise ValueError(f"Failed to create bucket: {create_error}")
            else:
                raise ValueError(f"Failed to check bucket: {e}")

    def _enable_bucket_versioning(self) -> None:
        """Enable bucket versioning (HIPAA requirement)."""
        try:
            self.s3_client.put_bucket_versioning(
                Bucket=self.bucket_name,
                VersioningConfiguration={'Status': 'Enabled'}
            )
            logger.info(f"Bucket versioning enabled for {self.bucket_name}")
        except ClientError as e:
            logger.error(f"Failed to enable versioning: {e}")
            raise

    def _enable_bucket_encryption(self) -> None:
        """Enable server-side encryption (HIPAA requirement)."""
        try:
            self.s3_client.put_bucket_encryption(
                Bucket=self.bucket_name,
                ServerSideEncryptionConfiguration={
                    'Rules': [{
                        'ApplyServerSideEncryptionByDefault': {
                            'SSEAlgorithm': self.encryption_type
                        },
                        'BucketKeyEnabled': True
                    }]
                }
            )
            logger.info(f"Bucket encryption enabled: {self.encryption_type}")
        except ClientError as e:
            logger.error(f"Failed to enable encryption: {e}")
            raise

    def _generate_unique_filename(self, original_filename: str) -> str:
        """
        Generate unique filename with timestamp and UUID.

        Args:
            original_filename: Original filename from upload

        Returns:
            Unique filename (format: YYYYMMDD_UUID_originalname.ext)
        """
        # Extract file extension
        file_ext = Path(original_filename).suffix.lower()

        # Generate timestamp (YYYYMMDD format)
        timestamp = datetime.utcnow().strftime("%Y%m%d")

        # Generate short UUID (8 characters)
        unique_id = str(uuid.uuid4())[:8]

        # Get base filename (limit length to prevent issues)
        base_name = Path(original_filename).stem[:50]

        # Create unique filename
        unique_filename = f"{timestamp}_{unique_id}_{base_name}{file_ext}"

        return unique_filename

    def _generate_s3_key(self, user_id: str, filename: str) -> str:
        """
        Generate S3 key with organized structure.

        Structure: uploads/{user_id}/{YYYY}/{MM}/{filename}

        Args:
            user_id: User ID
            filename: Filename

        Returns:
            S3 key path
        """
        # Organize by year/month for better management
        now = datetime.utcnow()
        year_month = f"{now.year}/{now.month:02d}"

        s3_key = f"uploads/{user_id}/{year_month}/{filename}"
        return s3_key

    def upload_file(
        self,
        file_content: bytes,
        original_filename: str,
        user_id: str,
        metadata: Optional[Dict[str, str]] = None
    ) -> Tuple[str, str]:
        """
        Upload file to S3 with encryption and metadata.

        Args:
            file_content: File content as bytes
            original_filename: Original filename
            user_id: User ID (for organization and audit trail)
            metadata: Optional metadata for HIPAA audit (e.g., data_classification, uploaded_by)

        Returns:
            Tuple of (stored_filename, s3_key)

        Raises:
            ValueError: If file content is empty or filename is invalid
            IOError: If upload fails
        """
        # Validate inputs
        if not file_content:
            raise ValueError("File content cannot be empty")

        if not original_filename or not original_filename.strip():
            raise ValueError("Invalid filename")

        # Generate unique filename and S3 key
        stored_filename = self._generate_unique_filename(original_filename)
        s3_key = self._generate_s3_key(user_id, stored_filename)

        # Prepare metadata
        upload_metadata = metadata or {}
        upload_metadata.update({
            'original_filename': original_filename,
            'uploaded_by': user_id,
            'upload_timestamp': datetime.utcnow().isoformat()
        })

        try:
            # Upload to S3 with encryption
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=s3_key,
                Body=file_content,
                ServerSideEncryption=self.encryption_type,
                Metadata=upload_metadata,
                ContentType=self._get_content_type(original_filename)
            )

            logger.info(
                f"File uploaded to S3: bucket={self.bucket_name}, "
                f"key={s3_key}, size={len(file_content)} bytes, user={user_id}"
            )

            return stored_filename, s3_key

        except (ClientError, BotoCoreError) as e:
            logger.error(f"Failed to upload file to S3: {e}", exc_info=True)
            raise IOError(f"Failed to upload file to S3: {e}")

    def download_file(
        self,
        s3_key: str,
        version_id: Optional[str] = None
    ) -> bytes:
        """
        Download file from S3.

        Args:
            s3_key: S3 key path
            version_id: Optional version ID for versioned retrieval

        Returns:
            File content as bytes

        Raises:
            FileNotFoundError: If file doesn't exist
            IOError: If download fails
        """
        try:
            # Download from S3
            params = {
                'Bucket': self.bucket_name,
                'Key': s3_key
            }

            if version_id:
                params['VersionId'] = version_id

            response = self.s3_client.get_object(**params)

            file_content = response['Body'].read()

            logger.info(
                f"File downloaded from S3: bucket={self.bucket_name}, "
                f"key={s3_key}, size={len(file_content)} bytes"
            )

            return file_content

        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', '')
            if error_code == 'NoSuchKey':
                raise FileNotFoundError(f"File not found in S3: {s3_key}")
            else:
                logger.error(f"Failed to download file from S3: {e}", exc_info=True)
                raise IOError(f"Failed to download file from S3: {e}")
        except Exception as e:
            logger.error(f"Unexpected error downloading file: {e}", exc_info=True)
            raise IOError(f"Failed to download file from S3: {e}")

    def delete_file(self, s3_key: str) -> bool:
        """
        Delete file from S3.

        Note: If versioning is enabled, this creates a delete marker
        but preserves all versions for HIPAA audit trail.

        Args:
            s3_key: S3 key path

        Returns:
            True if deleted successfully, False if file doesn't exist
        """
        try:
            # Check if file exists first
            try:
                self.s3_client.head_object(
                    Bucket=self.bucket_name,
                    Key=s3_key
                )
            except ClientError as e:
                error_code = e.response.get('Error', {}).get('Code', '')
                if error_code == 'NoSuchKey' or error_code == '404':
                    logger.warning(f"File not found for deletion: {s3_key}")
                    return False
                raise

            # File exists, delete it
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )

            logger.info(
                f"File deleted from S3: bucket={self.bucket_name}, key={s3_key}"
            )

            return True

        except ClientError as e:
            logger.error(f"Failed to delete file from S3: {e}", exc_info=True)
            return False

    def generate_presigned_url(
        self,
        s3_key: str,
        expiration: int = 3600,
        http_method: str = "GET"
    ) -> str:
        """
        Generate pre-signed URL for secure temporary access.

        Args:
            s3_key: S3 key path
            expiration: URL expiration time in seconds (default: 1 hour)
            http_method: HTTP method (GET for download, PUT for upload)

        Returns:
            Pre-signed URL

        Raises:
            ValueError: If parameters are invalid
        """
        try:
            # Map HTTP method to S3 operation
            operation_map = {
                'GET': 'get_object',
                'PUT': 'put_object'
            }

            operation = operation_map.get(http_method.upper())
            if not operation:
                raise ValueError(f"Invalid HTTP method: {http_method}")

            # Generate pre-signed URL
            url = self.s3_client.generate_presigned_url(
                ClientMethod=operation,
                Params={
                    'Bucket': self.bucket_name,
                    'Key': s3_key
                },
                ExpiresIn=expiration
            )

            logger.info(
                f"Generated pre-signed URL: key={s3_key}, "
                f"method={http_method}, expiration={expiration}s"
            )

            return url

        except ClientError as e:
            logger.error(f"Failed to generate pre-signed URL: {e}", exc_info=True)
            raise ValueError(f"Failed to generate pre-signed URL: {e}")

    def _get_content_type(self, filename: str) -> str:
        """
        Get MIME type from filename.

        Args:
            filename: Filename with extension

        Returns:
            MIME type string
        """
        ext = Path(filename).suffix.lower()
        content_types = {
            '.pdf': 'application/pdf',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.doc': 'application/msword',
            '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        }
        return content_types.get(ext, 'application/octet-stream')


# Singleton instance
_s3_storage_service: Optional[S3StorageService] = None


def get_s3_storage_service() -> S3StorageService:
    """
    Get S3 storage service singleton.

    Configuration from environment variables:
    - AWS_S3_BUCKET: S3 bucket name (required)
    - AWS_REGION: AWS region (default: us-east-1)
    - AWS_ACCESS_KEY_ID: AWS access key (optional if using IAM role)
    - AWS_SECRET_ACCESS_KEY: AWS secret key (optional if using IAM role)
    - S3_ENABLE_VERSIONING: Enable versioning (default: true)
    - S3_ENCRYPTION_TYPE: Encryption type (default: AES256)

    Returns:
        S3StorageService instance

    Raises:
        ValueError: If required configuration is missing
    """
    global _s3_storage_service

    if _s3_storage_service is None:
        bucket_name = os.getenv("AWS_S3_BUCKET")
        if not bucket_name:
            raise ValueError(
                "AWS_S3_BUCKET environment variable is required for S3 storage"
            )

        region = os.getenv("AWS_REGION", "us-east-1")
        enable_versioning = os.getenv("S3_ENABLE_VERSIONING", "true").lower() == "true"
        encryption_type = os.getenv("S3_ENCRYPTION_TYPE", "AES256")

        _s3_storage_service = S3StorageService(
            bucket_name=bucket_name,
            region=region,
            enable_versioning=enable_versioning,
            encryption_type=encryption_type,
            create_bucket_if_not_exists=True
        )

    return _s3_storage_service
