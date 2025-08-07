from minio import Minio
from minio.error import S3Error
from minio.commonconfig import Tags
from minio.retention import Retention
from typing import Optional, List, IO
from datetime import datetime, timedelta
import logging
import io
from .config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)

class MinIOClient:
    def __init__(self):
        """Initialize MinIO client with connection settings"""
        self.client = Minio(
            settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=False  # Set to True for HTTPS in production
        )
        self.bucket_name = settings.minio_bucket_name
        self._ensure_bucket_exists()

    def _ensure_bucket_exists(self) -> None:
        """Ensure the bucket exists, create if it doesn't"""
        try:
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name)
                logger.info(f"Created MinIO bucket: {self.bucket_name}")
            else:
                logger.info(f"MinIO bucket exists: {self.bucket_name}")
        except S3Error as e:
            logger.error(f"Error ensuring bucket exists: {e}")
            raise

    def upload_file(
        self, 
        object_name: str, 
        data: bytes, 
        content_type: str = "application/octet-stream",
        metadata: Optional[dict] = None
    ) -> bool:
        """
        Upload a file to MinIO
        
        Args:
            object_name: The name of the object in MinIO
            data: File data as bytes
            content_type: MIME type of the file
            metadata: Additional metadata to store with the file
            
        Returns:
            bool: True if upload successful, False otherwise
        """
        try:
            # Convert data to BytesIO if it's bytes
            if isinstance(data, bytes):
                data_stream = io.BytesIO(data)
            else:
                data_stream = data

            # Add default metadata
            if metadata is None:
                metadata = {}
            
            metadata.update({
                "upload_date": datetime.now().isoformat(),
                "uploaded_by": "file_manager"
            })

            # Upload the file
            self.client.put_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                data=data_stream,
                length=len(data) if isinstance(data, bytes) else data_stream.getbuffer().nbytes,
                content_type=content_type,
                metadata=metadata
            )
            
            logger.info(f"Successfully uploaded file: {object_name}")
            return True
            
        except S3Error as e:
            logger.error(f"Failed to upload file {object_name}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error uploading file {object_name}: {e}")
            return False

    def download_file(self, object_name: str) -> Optional[bytes]:
        """
        Download a file from MinIO
        
        Args:
            object_name: The name of the object in MinIO
            
        Returns:
            bytes: File data if successful, None otherwise
        """
        try:
            response = self.client.get_object(self.bucket_name, object_name)
            data = response.read()
            response.close()
            response.release_conn()
            
            logger.info(f"Successfully downloaded file: {object_name}")
            return data
            
        except S3Error as e:
            logger.error(f"Failed to download file {object_name}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error downloading file {object_name}: {e}")
            return None

    def get_presigned_download_url(
        self, 
        object_name: str, 
        expires: timedelta = timedelta(hours=1)
    ) -> Optional[str]:
        """
        Generate a presigned URL for downloading a file
        
        Args:
            object_name: The name of the object in MinIO
            expires: How long the URL should be valid
            
        Returns:
            str: Presigned URL if successful, None otherwise
        """
        try:
            url = self.client.presigned_get_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                expires=expires
            )
            
            logger.info(f"Generated presigned URL for: {object_name}")
            return url
            
        except S3Error as e:
            logger.error(f"Failed to generate presigned URL for {object_name}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error generating presigned URL for {object_name}: {e}")
            return None

    def get_presigned_upload_url(
        self, 
        object_name: str, 
        expires: timedelta = timedelta(hours=1)
    ) -> Optional[str]:
        """
        Generate a presigned URL for uploading a file
        
        Args:
            object_name: The name of the object in MinIO
            expires: How long the URL should be valid
            
        Returns:
            str: Presigned URL if successful, None otherwise
        """
        try:
            url = self.client.presigned_put_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                expires=expires
            )
            
            logger.info(f"Generated presigned upload URL for: {object_name}")
            return url
            
        except S3Error as e:
            logger.error(f"Failed to generate presigned upload URL for {object_name}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error generating presigned upload URL for {object_name}: {e}")
            return None

    def delete_file(self, object_name: str) -> bool:
        """
        Delete a file from MinIO
        
        Args:
            object_name: The name of the object in MinIO
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        try:
            self.client.remove_object(self.bucket_name, object_name)
            logger.info(f"Successfully deleted file: {object_name}")
            return True
            
        except S3Error as e:
            logger.error(f"Failed to delete file {object_name}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error deleting file {object_name}: {e}")
            return False

    def delete_files(self, object_names: List[str]) -> List[str]:
        """
        Delete multiple files from MinIO
        
        Args:
            object_names: List of object names to delete
            
        Returns:
            List[str]: List of successfully deleted object names
        """
        deleted_files = []
        
        try:
            # Use remove_objects for bulk deletion
            from minio.deleteobjects import DeleteObject
            delete_objects = [DeleteObject(name) for name in object_names]
            
            errors = self.client.remove_objects(self.bucket_name, delete_objects)
            
            # Check for errors
            error_objects = []
            for error in errors:
                error_objects.append(error.object_name)
                logger.error(f"Failed to delete {error.object_name}: {error.message}")
            
            # Return successfully deleted files
            deleted_files = [name for name in object_names if name not in error_objects]
            
            logger.info(f"Successfully deleted {len(deleted_files)} files")
            return deleted_files
            
        except Exception as e:
            logger.error(f"Unexpected error during bulk deletion: {e}")
            return []

    def file_exists(self, object_name: str) -> bool:
        """
        Check if a file exists in MinIO
        
        Args:
            object_name: The name of the object in MinIO
            
        Returns:
            bool: True if file exists, False otherwise
        """
        try:
            self.client.stat_object(self.bucket_name, object_name)
            return True
        except S3Error:
            return False
        except Exception as e:
            logger.error(f"Error checking if file exists {object_name}: {e}")
            return False

    def get_file_info(self, object_name: str) -> Optional[dict]:
        """
        Get file information from MinIO
        
        Args:
            object_name: The name of the object in MinIO
            
        Returns:
            dict: File information if successful, None otherwise
        """
        try:
            stat = self.client.stat_object(self.bucket_name, object_name)
            
            return {
                "object_name": object_name,
                "size": stat.size,
                "etag": stat.etag,
                "last_modified": stat.last_modified,
                "content_type": stat.content_type,
                "metadata": stat.metadata
            }
            
        except S3Error as e:
            logger.error(f"Failed to get file info for {object_name}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error getting file info for {object_name}: {e}")
            return None

    def list_files(self, prefix: str = "", recursive: bool = True) -> List[dict]:
        """
        List files in the bucket
        
        Args:
            prefix: Filter objects by prefix
            recursive: List recursively
            
        Returns:
            List[dict]: List of file information
        """
        try:
            objects = self.client.list_objects(
                self.bucket_name, 
                prefix=prefix, 
                recursive=recursive
            )
            
            files = []
            for obj in objects:
                files.append({
                    "object_name": obj.object_name,
                    "size": obj.size,
                    "etag": obj.etag,
                    "last_modified": obj.last_modified,
                    "is_dir": obj.is_dir
                })
            
            return files
            
        except S3Error as e:
            logger.error(f"Failed to list files: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error listing files: {e}")
            return []

    def copy_file(self, source_object: str, dest_object: str) -> bool:
        """
        Copy a file within MinIO
        
        Args:
            source_object: Source object name
            dest_object: Destination object name
            
        Returns:
            bool: True if copy successful, False otherwise
        """
        try:
            from minio.commonconfig import CopySource
            
            copy_source = CopySource(self.bucket_name, source_object)
            self.client.copy_object(
                bucket_name=self.bucket_name,
                object_name=dest_object,
                source=copy_source
            )
            
            logger.info(f"Successfully copied {source_object} to {dest_object}")
            return True
            
        except S3Error as e:
            logger.error(f"Failed to copy file from {source_object} to {dest_object}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error copying file: {e}")
            return False

    def get_bucket_stats(self) -> Optional[dict]:
        """
        Get bucket statistics
        
        Returns:
            dict: Bucket statistics if successful, None otherwise
        """
        try:
            objects = list(self.client.list_objects(self.bucket_name, recursive=True))
            
            total_size = sum(obj.size for obj in objects)
            file_count = len(objects)
            
            return {
                "bucket_name": self.bucket_name,
                "file_count": file_count,
                "total_size": total_size,
                "total_size_mb": round(total_size / (1024 * 1024), 2)
            }
            
        except S3Error as e:
            logger.error(f"Failed to get bucket stats: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error getting bucket stats: {e}")
            return None

# Create global MinIO client instance
minio_client = MinIOClient()
