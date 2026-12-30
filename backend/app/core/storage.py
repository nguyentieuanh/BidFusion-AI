from io import BytesIO

from minio import Minio

from app.config import settings


class MinIOClient:
    def __init__(self) -> None:
        self._client = Minio(
            endpoint=f"{settings.MINIO_HOST}:{settings.MINIO_PORT}",
            access_key=settings.MINIO_ROOT_USER,
            secret_key=settings.MINIO_ROOT_PASSWORD,
            secure=False,
        )
        self._bucket = settings.MINIO_BUCKET

    def ensure_bucket(self) -> None:
        if not self._client.bucket_exists(self._bucket):
            self._client.make_bucket(self._bucket)

    def upload_file(self, object_name: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        self._client.put_object(
            self._bucket,
            object_name,
            BytesIO(data),
            length=len(data),
            content_type=content_type,
        )
        return object_name

    def download_file(self, object_name: str) -> bytes:
        response = self._client.get_object(self._bucket, object_name)
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()

    def delete_file(self, object_name: str) -> None:
        self._client.remove_object(self._bucket, object_name)

    def get_presigned_url(self, object_name: str, expires_hours: int = 1) -> str:
        from datetime import timedelta

        return self._client.presigned_get_object(
            self._bucket, object_name, expires=timedelta(hours=expires_hours)
        )


minio_client = MinIOClient()
