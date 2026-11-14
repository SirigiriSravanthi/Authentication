"""
SQLAlchemy Database Configuration & Connection Management
Initializes connection pool, session factory, and FastAPI DB dependency.
"""

from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from app.config import get_settings
import logging

logger = logging.getLogger(__name__)
settings = get_settings()

# Engine configuration with production connection pooling parameters
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,       # Verifies connection vitality before checkout
    pool_size=10,             # Number of persistent connections kept open
    max_overflow=20,          # Extra connections allowed during peak bursts
    pool_recycle=3600,        # Recycles connections every hour to prevent MySQL wait_timeout
    echo=False                # Set to True only when debugging raw SQL queries
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI Dependency that provides a transactional database session per request.
    Guarantees the session is closed when the request lifecycle ends.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
