"""Database connection and session management"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    AsyncEngine,
    create_async_engine,
    async_sessionmaker
)
from sqlalchemy.orm import declarative_base
from neo4j import AsyncGraphDatabase, AsyncDriver

from src.config.settings import settings


# SQLAlchemy Base
Base = declarative_base()

# PostgreSQL Engine and Session
_postgres_engine: AsyncEngine | None = None
_async_session_maker: async_sessionmaker | None = None

# Neo4j Driver
_neo4j_driver: AsyncDriver | None = None


def get_postgres_engine() -> AsyncEngine:
    """Get or create PostgreSQL engine"""
    global _postgres_engine
    if _postgres_engine is None:
        # Convert postgresql:// to postgresql+asyncpg://
        db_url = settings.db_url.replace("postgresql://", "postgresql+asyncpg://")
        _postgres_engine = create_async_engine(
            db_url,
            echo=settings.debug,
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20
        )
    return _postgres_engine


def get_session_maker() -> async_sessionmaker:
    """Get or create session maker"""
    global _async_session_maker
    if _async_session_maker is None:
        engine = get_postgres_engine()
        _async_session_maker = async_sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
    return _async_session_maker


@asynccontextmanager
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Get database session context manager"""
    session_maker = get_session_maker()
    async with session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


def get_neo4j_driver() -> AsyncDriver:
    """Get or create Neo4j driver"""
    global _neo4j_driver
    if _neo4j_driver is None:
        _neo4j_driver = AsyncGraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password)
        )
    return _neo4j_driver


@asynccontextmanager
async def get_neo4j_session():
    """Get Neo4j session context manager"""
    driver = get_neo4j_driver()
    async with driver.session(database=settings.neo4j_database) as session:
        yield session


async def close_connections():
    """Close all database connections"""
    global _postgres_engine, _neo4j_driver
    
    if _postgres_engine:
        await _postgres_engine.dispose()
        _postgres_engine = None
    
    if _neo4j_driver:
        await _neo4j_driver.close()
        _neo4j_driver = None
