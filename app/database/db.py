from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import DATABASE_URL, TEST_DATABASE_URL


# Validate development database configuration
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not configured.")


# Development database engine
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)


# Base class for all database models
class Base(DeclarativeBase):
    pass


# Development database session factory
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


# Validate test database configuration
if not TEST_DATABASE_URL:
    raise RuntimeError("TEST_DATABASE_URL is not configured.")


# Test database engine
test_engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True,
)


# Test database session factory
TestSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    expire_on_commit=False,
)