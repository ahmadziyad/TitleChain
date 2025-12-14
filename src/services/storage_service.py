"""Document storage service using S3-compatible storage (MinIO)"""

from typing import BinaryIO
from datetime import timedelta
import structlog
from minio import Minio
from minio.error import S3Error

from src.config import settings

logger = structlog.get_logger(__name__)


class StorageService:
    """
    S3-compatible storage service for document persistence.
    Uses MinIO for local development and can work with AWS S3 in production.
    
    Requirement 1.3: Integrate S3-compatible storage client for document persistence
    """
    
    def __init__(self):
        """Initialize MinIO client"""
        self.client = Minio(
            settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_secure
        )
        self.bucket_name = settings.minio_bucket
        self._ensure_bucket_exists()
    
    def _ensure_bucket_exists(self):
        """Ensure the storage bucket exists"""
        try:
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name)
                logger.info("storage_bucket_created", bucket=self.bucket_name)
            else:
                logger.info("storage_bucket_exists", bucket=self.bucket_name)
        except S3Error as e:
            logger.error(
                "storage_bucket_check_failed",
                bucket=self.bucket_name,
                error=str(e)
            )
            raise
    
    def upload_document(
        self,
        property_id: str,
        document_id: str,
        filename: str,
        file_data: BinaryIO,
        file_size: int,
        content_type: str = "application/octet-stream"
    ) -> str:
        """
        Upload document to storage.
        Returns storage location (object key).
        
        Requirement 1.3: Store documents in S3-compatible storage
        """
        # Create object key: property_id/document_id/filename
        object_key = f"{property_id}/{document_id}/{filename}"
        
        try:
            # Reset file pointer to beginning
            file_data.seek(0)
            
            # Upload to MinIO
            self.client.put_object(
                bucket_name=self.bucket_name,
                object_name=object_key,
                data=file_data,
                length=file_size,
                content_type=content_type
            )
            
            logger.info(
                "document_uploaded_to_storage",
                property_id=property_id,
                document_id=document_id,
                object_key=object_key,
                file_size=file_size
            )
            
            # Return storage location
            return f"s3://{self.bucket_name}/{object_key}"
            
        except S3Error as e:
            logger.error(
                "document_upload_failed",
                property_id=property_id,
                document_id=document_id,
                error=str(e)
            )
            raise
    
    def download_document(self, storage_location: str) -> bytes:
        """
        Download document from storage.
        Returns document bytes.
        """
        # Parse storage location: s3://bucket/object_key
        if not storage_location.startswith("s3://"):
            raise ValueError(f"Invalid storage location: {storage_location}")
        
        parts = storage_location.replace("s3://", "").split("/", 1)
        if len(parts) != 2:
            raise ValueError(f"Invalid storage location format: {storage_location}")
        
        bucket_name, object_key = parts
        
        try:
            response = self.client.get_object(bucket_name, object_key)
            data = response.read()
            response.close()
            response.release_conn()
            
            logger.info(
                "document_downloaded_from_storage",
                storage_location=storage_location,
                size=len(data)
            )
            
            return data
            
        except S3Error as e:
            logger.error(
                "document_download_failed",
                storage_location=storage_location,
                error=str(e)
            )
            raise
    
    def delete_document(self, storage_location: str) -> None:
        """Delete document from storage"""
        # Parse storage location
        if not storage_location.startswith("s3://"):
            raise ValueError(f"Invalid storage location: {storage_location}")
        
        parts = storage_location.replace("s3://", "").split("/", 1)
        if len(parts) != 2:
            raise ValueError(f"Invalid storage location format: {storage_location}")
        
        bucket_name, object_key = parts
        
        try:
            self.client.remove_object(bucket_name, object_key)
            
            logger.info(
                "document_deleted_from_storage",
                storage_location=storage_location
            )
            
        except S3Error as e:
            logger.error(
                "document_deletion_failed",
                storage_location=storage_location,
                error=str(e)
            )
            raise
    
    def get_presigned_url(
        self,
        storage_location: str,
        expires: timedelta = timedelta(hours=1)
    ) -> str:
        """
        Get presigned URL for temporary document access.
        Returns URL valid for specified duration.
        """
        # Parse storage location
        if not storage_location.startswith("s3://"):
            raise ValueError(f"Invalid storage location: {storage_location}")
        
        parts = storage_location.replace("s3://", "").split("/", 1)
        if len(parts) != 2:
            raise ValueError(f"Invalid storage location format: {storage_location}")
        
        bucket_name, object_key = parts
        
        try:
            url = self.client.presigned_get_object(
                bucket_name,
                object_key,
                expires=expires
            )
            
            logger.info(
                "presigned_url_generated",
                storage_location=storage_location,
                expires_seconds=expires.total_seconds()
            )
            
            return url
            
        except S3Error as e:
            logger.error(
                "presigned_url_generation_failed",
                storage_location=storage_location,
                error=str(e)
            )
            raise


# Global storage service instance
storage_service = StorageService()
