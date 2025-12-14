"""Initialize all databases (PostgreSQL and Neo4j)"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.infrastructure.database import get_postgres_engine, get_neo4j_session, Base
from src.infrastructure.neo4j_schema import create_neo4j_schema
from src.infrastructure.db_models import (
    DocumentModel,
    PropertyModel,
    EntityModel,
    RelationshipModel,
    TransactionModel,
    EncumbranceModel,
    ValidationResultModel,
    ValidationIssueModel
)


async def init_postgres():
    """Initialize PostgreSQL database"""
    print("Initializing PostgreSQL database...")
    
    engine = get_postgres_engine()
    
    async with engine.begin() as conn:
        # Drop all tables (for development)
        await conn.run_sync(Base.metadata.drop_all)
        # Create all tables
        await conn.run_sync(Base.metadata.create_all)
    
    print("PostgreSQL database initialized successfully!")


async def init_neo4j():
    """Initialize Neo4j database"""
    print("Initializing Neo4j database...")
    
    async with get_neo4j_session() as session:
        # Clear existing data (for development)
        await session.run("MATCH (n) DETACH DELETE n")
        
        # Create schema
        await create_neo4j_schema(session)
    
    print("Neo4j database initialized successfully!")


async def main():
    """Initialize all databases"""
    try:
        await init_postgres()
        await init_neo4j()
        print("\nAll databases initialized successfully!")
    except Exception as e:
        print(f"\nError initializing databases: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
