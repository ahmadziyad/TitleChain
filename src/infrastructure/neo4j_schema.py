"""Neo4j schema initialization and constraints"""

from typing import List
from neo4j import AsyncSession


async def create_neo4j_schema(session: AsyncSession) -> None:
    """
    Create Neo4j schema with constraints and indexes for title chain graph.
    
    Graph Structure:
    - Nodes: Entity (persons, organizations)
    - Edges: Transaction (ownership transfers, encumbrances)
    """
    
    # Create constraints for Entity nodes
    constraints = [
        # Unique constraint on entity_id
        """
        CREATE CONSTRAINT entity_id_unique IF NOT EXISTS
        FOR (e:Entity) REQUIRE e.entity_id IS UNIQUE
        """,
        
        # Unique constraint on property_id
        """
        CREATE CONSTRAINT property_id_unique IF NOT EXISTS
        FOR (p:Property) REQUIRE p.property_id IS UNIQUE
        """,
    ]
    
    # Create indexes for better query performance
    indexes = [
        # Index on entity type
        """
        CREATE INDEX entity_type_idx IF NOT EXISTS
        FOR (e:Entity) ON (e.entity_type)
        """,
        
        # Index on entity normalized value
        """
        CREATE INDEX entity_normalized_value_idx IF NOT EXISTS
        FOR (e:Entity) ON (e.normalized_value)
        """,
        
        # Index on transaction date
        """
        CREATE INDEX transaction_date_idx IF NOT EXISTS
        FOR ()-[t:TRANSFERRED]->() ON (t.transaction_date)
        """,
        
        # Index on property jurisdiction
        """
        CREATE INDEX property_jurisdiction_idx IF NOT EXISTS
        FOR (p:Property) ON (p.jurisdiction)
        """,
    ]
    
    # Execute constraints
    for constraint in constraints:
        await session.run(constraint)
    
    # Execute indexes
    for index in indexes:
        await session.run(index)


async def get_cypher_queries() -> dict:
    """Get common Cypher queries for title chain operations"""
    
    return {
        # Create entity node
        "create_entity": """
            MERGE (e:Entity {entity_id: $entity_id})
            SET e.entity_type = $entity_type,
                e.value = $value,
                e.normalized_value = $normalized_value,
                e.confidence = $confidence,
                e.created_at = datetime($created_at)
            RETURN e
        """,
        
        # Create property node
        "create_property": """
            MERGE (p:Property {property_id: $property_id})
            SET p.legal_description = $legal_description,
                p.jurisdiction = $jurisdiction,
                p.parcel_number = $parcel_number,
                p.created_at = datetime($created_at)
            RETURN p
        """,
        
        # Create ownership transfer relationship
        "create_transfer": """
            MATCH (grantor:Entity {entity_id: $grantor_id})
            MATCH (grantee:Entity {entity_id: $grantee_id})
            MATCH (property:Property {property_id: $property_id})
            MERGE (grantor)-[t:TRANSFERRED {transaction_id: $transaction_id}]->(grantee)
            SET t.transaction_date = datetime($transaction_date),
                t.transaction_type = $transaction_type,
                t.document_id = $document_id,
                t.consideration = $consideration,
                t.recording_date = datetime($recording_date)
            MERGE (grantee)-[:OWNS]->(property)
            RETURN t
        """,
        
        # Create encumbrance relationship
        "create_encumbrance": """
            MATCH (creditor:Entity {entity_id: $creditor_id})
            MATCH (debtor:Entity {entity_id: $debtor_id})
            MATCH (property:Property {property_id: $property_id})
            MERGE (creditor)-[e:ENCUMBERS {encumbrance_id: $encumbrance_id}]->(property)
            SET e.encumbrance_type = $encumbrance_type,
                e.status = $status,
                e.recording_date = datetime($recording_date),
                e.amount = $amount,
                e.priority = $priority,
                e.document_id = $document_id
            MERGE (debtor)-[:SUBJECT_TO]->(e)
            RETURN e
        """,
        
        # Get title chain for property
        "get_title_chain": """
            MATCH (p:Property {property_id: $property_id})
            OPTIONAL MATCH (grantor:Entity)-[t:TRANSFERRED]->(grantee:Entity)-[:OWNS]->(p)
            RETURN grantor, t, grantee
            ORDER BY t.transaction_date ASC
        """,
        
        # Get current owner
        "get_current_owner": """
            MATCH (p:Property {property_id: $property_id})
            MATCH (owner:Entity)-[:OWNS]->(p)
            RETURN owner
            ORDER BY owner.created_at DESC
            LIMIT 1
        """,
        
        # Get all encumbrances for property
        "get_encumbrances": """
            MATCH (p:Property {property_id: $property_id})
            MATCH (creditor:Entity)-[e:ENCUMBERS]->(p)
            OPTIONAL MATCH (debtor:Entity)-[:SUBJECT_TO]->(e)
            RETURN creditor, e, debtor
            ORDER BY e.priority ASC
        """,
        
        # Find breaks in chain (grantee doesn't match next grantor)
        "find_chain_breaks": """
            MATCH (p:Property {property_id: $property_id})
            MATCH path = (start:Entity)-[t1:TRANSFERRED*]->(end:Entity)-[:OWNS]->(p)
            WITH relationships(path) as transfers
            UNWIND range(0, size(transfers)-2) as i
            WITH transfers[i] as current, transfers[i+1] as next
            WHERE endNode(current).entity_id <> startNode(next).entity_id
            RETURN current, next
        """,
    }
