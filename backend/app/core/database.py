import logging
from typing import Generator
from urllib.parse import quote_plus
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from app.core.config import settings

logger = logging.getLogger(__name__)


def resolve_database_url() -> str:
    """
    Resolves the SQLAlchemy database URL, supporting Cloud SQL Auth Proxy
    Unix domain sockets when CLOUD_SQL_CONNECTION_NAME is set on Cloud Run / GKE.
    """
    db_url = settings.DATABASE_URL
    if (
        settings.CLOUD_SQL_CONNECTION_NAME
        and db_url.startswith("sqlite")
    ):
        user = quote_plus(settings.POSTGRES_USER)
        password = quote_plus(settings.POSTGRES_PASSWORD)
        db_name = settings.POSTGRES_DB
        socket_dir = f"/cloudsql/{settings.CLOUD_SQL_CONNECTION_NAME}"
        return f"postgresql+psycopg://{user}:{password}@/{db_name}?host={socket_dir}"
    return db_url


EFFECTIVE_DATABASE_URL = resolve_database_url()

# Engine configuration with pooling & SQLite compatibility
connect_args = {}
if EFFECTIVE_DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(
    EFFECTIVE_DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    echo=False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """FastAPI Dependency for database session management."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Initializes schema and verifies extensions."""
    # If postgres (including Cloud SQL), enable pgvector extension if available
    if "postgresql" in EFFECTIVE_DATABASE_URL:
        try:
            with engine.connect() as conn:
                conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
                conn.commit()
                logger.info("pgvector extension verified or created.")
        except Exception as e:
            logger.warning(f"Could not initialize pgvector extension: {e}")

    Base.metadata.create_all(bind=engine)
    logger.info("Database tables verified.")
