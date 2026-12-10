
"""S3-compatible object storage service for Cloudflare R2."""

import logging
from datetime import timedelta
from typing import Optional, Dict, Any

from minio import Minio
from minio.error import S3Error

from app.config.settings import settings
from app.exceptions.storage import (
    MinioConnectionError,
    MinioUploadError,
    MinioDeleteError,
    StorageError,
)

logger = logging.getLogger("talentai.services.storage")


class MinioStorageService:
    """Storage service using the MinIO SDK with Cloudflare R2."""

    def __init__(self) -> None:
        self.endpoint = settings.minio.endpoint
        self.access_key = settings.minio.access_key
        self.secret_key = settings.minio.secret_key
        self.secure = settings.minio.secure
        self.bucket = settings.minio.bucket
        self.region = settings.minio.region

        try:
            self.client = Minio(
                endpoint=self.endpoint,
                access_key=self.access_key,
                secret_key=self.secret_key,
                secure=self.secure,
                region=self.region,
            )

            logger.info(
                "S3-compatible storage client initialized: %s",
                self.endpoint,
            )

        except Exception as e:
            logger.exception("Storage client initialization failed")
            raise MinioConnectionError(
                "Failed to initialize object storage client."
            ) from e

    def upload_object(
        self,
        bucket_name: str,
        object_key: str,
        data,
        length: int,
        content_type: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Upload an object to the pre-created R2 bucket."""

        try:
            result = self.client.put_object(
                bucket_name=bucket_name,
                object_name=object_key,
                data=data,
                length=length,
                content_type=content_type,
                metadata=metadata,
            )

            if result.etag is None:
                raise MinioUploadError(
                    "Upload completed without an ETag."
                )

            logger.info(
                "Uploaded object '%s' to bucket '%s'.",
                object_key,
                bucket_name,
            )

            return result.etag

        except MinioUploadError:
            raise

        except Exception as e:
            logger.exception(
                "Failed to upload object '%s' to bucket '%s'.",
                object_key,
                bucket_name,
            )
            raise MinioUploadError(
                "Failed to upload file to object storage."
            ) from e

    def delete_object(
        self,
        bucket_name: str,
        object_key: str,
    ) -> None:
        """Delete an object from storage."""

        try:
            self.client.remove_object(
                bucket_name,
                object_key,
            )

            logger.info(
                "Deleted object '%s' from bucket '%s'.",
                object_key,
                bucket_name,
            )

        except Exception as e:
            logger.exception(
                "Failed to delete object '%s'.",
                object_key,
            )
            raise MinioDeleteError(
                "Failed to delete file from object storage."
            ) from e

    def object_exists(
        self,
        bucket_name_or_key: str,
        object_key: Optional[str] = None,
    ) -> bool:
        """Check whether an object exists."""

        if object_key is None:
            bucket = self.bucket
            key = bucket_name_or_key
        else:
            bucket = bucket_name_or_key
            key = object_key

        try:
            self.client.stat_object(bucket, key)
            return True

        except S3Error as e:
            if e.code in ("NoSuchKey", "NoSuchObject", "NotFound"):
                return False

            logger.exception(
                "Storage error checking object '%s'.",
                key,
            )
            raise StorageError(
                "Failed to check object in storage."
            ) from e

        except Exception as e:
            logger.exception(
                "Unexpected error checking object '%s'.",
                key,
            )
            raise StorageError(
                "Failed to check object in storage."
            ) from e

    def get_object(
        self,
        bucket_name: str,
        object_key: str,
    ):
        """Retrieve an object stream from storage."""

        try:
            return self.client.get_object(
                bucket_name,
                object_key,
            )

        except Exception as e:
            logger.exception(
                "Failed to retrieve object '%s'.",
                object_key,
            )
            raise StorageError(
                "Failed to retrieve file from storage."
            ) from e

    def generate_presigned_url(
        self,
        bucket_name: str,
        object_key: str,
        expires_in_seconds: int = 3600,
    ) -> str:
        """Generate a temporary signed download URL."""

        try:
            return self.client.presigned_get_object(
                bucket_name=bucket_name,
                object_name=object_key,
                expires=timedelta(
                    seconds=expires_in_seconds
                ),
            )

        except Exception as e:
            logger.exception(
                "Failed to generate signed URL for '%s'.",
                object_key,
            )
            raise StorageError(
                "Failed to generate secure URL."
            ) from e
