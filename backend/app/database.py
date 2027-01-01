"""
database.py
-----------
Provides database connectivity using SQLAlchemy.
Abstracts session lifecycle for FastAPI dependency injection.
"""

import os
import re
import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("yojanamitra.database")

# Declarative Base does not depend on the engine — always define it so ORM models never fail to import.
Base = declarative_base()

# 1. Primary: Use DATABASE_URL if provided (e.g. Render managed PostgreSQL)
database_url = os.getenv("DATABASE_URL")

if database_url:
    # Strip accidental surrounding whitespace or quotes from dashboard env vars
    database_url = database_url.strip().strip('"').strip("'")
    # Normalize scheme to explicitly use psycopg2 (installed via psycopg2-binary).
    # SQLAlchemy 2.1+ defaults bare 'postgresql://' to psycopg v3 ('psycopg').
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql+psycopg2://", 1)
    elif database_url.startswith("postgresql+psycopg://"):
        database_url = database_url.replace("postgresql+psycopg://", "postgresql+psycopg2://", 1)
    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    SQLALCHEMY_DATABASE_URL = database_url
else:
    # 2. Fallback: Build the Database URL from individual environment variables for local development
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME", "gov_schemes")
    SQLALCHEMY_DATABASE_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"


def _sanitize_error(message: str) -> str:
    """Redact credentials if a connection URL appears in an exception message."""
    return re.sub(r"://([^:@\s]+):([^@\s]+)@", r"://\1:***@", message)


# Create SQLAlchemy engine
db_init_error = None
try:
    engine = create_engine(SQLALCHEMY_DATABASE_URL, pool_pre_ping=True)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
except Exception as e:
    db_init_error = _sanitize_error(f"{type(e).__name__}: {e}")
    logger.error(f"Failed to initialize database connection: {db_init_error}")
    print(f"Failed to initialize database connection: {db_init_error}")
    engine = None
    SessionLocal = None


def get_db():
    """
    Dependency function to yield a database session for incoming HTTP requests.
    Automatically closes the session after the request is processed.
    """
    if SessionLocal is None:
        detail = db_init_error or "Database session could not be established."
        raise ConnectionError(f"Database not initialized: {detail}")

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
