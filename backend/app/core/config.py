import os
from typing import List, Union
from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Core Application
    APP_NAME: str = "CampusAI"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    CORS_ORIGINS: List[str] = ["*"]

    # Cloud Provider ("gcp", "local")
    CLOUD_PROVIDER: str = "gcp"

    # Database Settings (Cloud SQL PostgreSQL / SQLite)
    POSTGRES_USER: str = "campusai_user"
    POSTGRES_PASSWORD: str = "campusai_secure_pass"
    POSTGRES_DB: str = "campusai_db"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    CLOUD_SQL_CONNECTION_NAME: str = ""
    DATABASE_URL: str = "sqlite:///./campusai.db"  # Defaults to local SQLite for zero-friction local run/test

    # Authentication & JWT
    JWT_SECRET_KEY: str = "campusai_super_secret_jwt_key_minimum_32_characters_for_security_2026"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # LLM Provider Configuration ("vertexai", "gemini", "ollama", "mock")
    LLM_PROVIDER: str = "vertexai"

    # Google Cloud & Vertex AI Settings
    GCP_PROJECT_ID: str = ""
    GCP_LOCATION: str = "us-central1"
    VERTEX_LOCATION: str = "global"
    VERTEX_MODEL_ID: str = "gemini-4-hydrogen"
    VERTEX_EMBEDDING_MODEL_ID: str = "gemini-embedding-001"
    VERTEX_MAX_TOKENS: int = 2048
    VERTEX_TEMPERATURE: float = 0.2
    GEMINI_API_KEY: str = ""
    GCP_MOCK_FALLBACK: bool = True

    # Google Cloud Storage (GCS) Document Storage
    GCS_BUCKET_DOCUMENTS: str = "campusai-academic-documents"

    # Google Cloud Speech & Translation Services
    GCP_TTS_VOICE_EN: str = "en-IN-Neural2-A"
    GCP_TTS_VOICE_HI: str = "hi-IN-Neural2-A"
    GCP_TTS_VOICE_TE: str = "te-IN-Standard-A"
    GCP_TRANSLATE_ENABLED: bool = True
    GCP_SECRET_MANAGER_ENABLED: bool = False

    # Ollama Settings
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2"
    OLLAMA_TIMEOUT: int = 45
    OLLAMA_TEMPERATURE: float = 0.2
    OLLAMA_KEEP_ALIVE: str = "5m"

    # Speech Services
    SPEECH_SERVICE_ENABLED: bool = True

    # MCP Server
    MCP_SERVER_HOST: str = "0.0.0.0"
    MCP_SERVER_PORT: int = 8001
    MCP_API_KEY: str = "campusai_mcp_secure_token_key_2026"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)


settings = Settings()
