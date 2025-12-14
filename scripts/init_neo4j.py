"""Initialize Neo4j schema with constraints and indexes"""

import asyncio
from src.infrastructure.database import get_neo4j_session
from src.infrastructure.neo4j_schema import create_neo4j_schema


async def main():
    """Initialize Neo4j schema"""
    print("Initializing Neo4j schema...")
    
    async with get_neo4j_session() as session:
        await create_neo4j_schema(session)
    
    print("Neo4j schema initialized successfully!")


if __name__ == "__main__":
    asyncio.run(main())
