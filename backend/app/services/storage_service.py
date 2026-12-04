import logging
from typing import Optional
from app.core.config import settings

logger = logging.getLogger(__name__)


def upload_document_to_gcs(
    content: bytes,
    object_name: str,
    content_type: str = "application/pdf",
    bucket_name: Optional[str] = None,
) -> Optional[str]:
    """
    Uploads academic document bytes to Google Cloud Storage (GCS).
    Returns the `gs://<bucket>/<object>` URI on success, or None when running in
    mock/local mode or when GCS credentials are unavailable.
    """
    target_bucket = bucket_name or settings.GCS_BUCKET_DOCUMENTS
    if not target_bucket:
        return None

    can_call_gcs = bool(settings.GCP_PROJECT_ID) and not settings.GCP_MOCK_FALLBACK
    if not can_call_gcs:
        logger.debug(f"GCS upload skipped (mock/local mode). Target would be gs://{target_bucket}/{object_name}")
        return None

    try:
        from google.cloud import storage

        client = storage.Client(project=settings.GCP_PROJECT_ID)
        bucket = client.bucket(target_bucket)
        blob = bucket.blob(object_name)
        blob.upload_from_string(content, content_type=content_type)
        gcs_uri = f"gs://{target_bucket}/{object_name}"
        logger.info(f"Uploaded document to GCS: {gcs_uri}")
        return gcs_uri
    except Exception as e:
        logger.warning(f"GCS upload failed for '{object_name}': {e}. Continuing with DB-only storage.")
        return None


def download_document_from_gcs(gcs_uri: str) -> Optional[bytes]:
    """
    Downloads document bytes from a `gs://<bucket>/<object>` URI.
    Returns None if GCS is disabled or download fails.
    """
    if not gcs_uri or not gcs_uri.startswith("gs://"):
        return None

    try:
        from google.cloud import storage

        path = gcs_uri[5:]
        bucket_name, object_name = path.split("/", 1)
        client = storage.Client(project=settings.GCP_PROJECT_ID or None)
        blob = client.bucket(bucket_name).blob(object_name)
        return blob.download_as_bytes()
    except Exception as e:
        logger.warning(f"GCS download failed for '{gcs_uri}': {e}")
        return None
