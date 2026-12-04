import logging
import os
from typing import Optional
from app.core.config import settings

logger = logging.getLogger(__name__)


def get_secret(secret_id: str, default: Optional[str] = None, version_id: str = "latest") -> Optional[str]:
    """
    Retrieves a secret from Google Cloud Secret Manager when enabled and configured,
    falling back seamlessly to environment variables or the provided default.
    """
    env_val = os.getenv(secret_id.upper().replace("-", "_"))
    if env_val:
        return env_val

    if not settings.GCP_SECRET_MANAGER_ENABLED or not settings.GCP_PROJECT_ID:
        return default

    try:
        from google.cloud import secretmanager

        client = secretmanager.SecretManagerServiceClient()
        name = f"projects/{settings.GCP_PROJECT_ID}/secrets/{secret_id}/versions/{version_id}"
        response = client.access_secret_version(request={"name": name})
        return response.payload.data.decode("UTF-8")
    except Exception as e:
        logger.warning(f"Secret Manager lookup failed for '{secret_id}': {e}. Using fallback.")
        return default
