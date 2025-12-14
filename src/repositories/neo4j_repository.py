"""Neo4j repository for title chain graph operations"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from neo4j import AsyncSession
from src.infrastructure.neo4j_schema import get_cypher_queries


class Neo4jRepository:
    """Repository for Neo4j graph database operations"""
    
    def __init__(self, session: AsyncSession):
        self.session = session
        self.queries = None
    
    async def _get_queries(self) -> Dict[str, str]:
        """Lazy load Cypher queries"""
        if self.queries is None:
            self.queries = await get_cypher_queries()
        return self.queries
    
    async def create_entity(
        self,
        entity_id: str,
        entity_type: str,
        value: str,
        normalized_value: str,
        confidence: float,
        created_at: datetime
    ) -> Dict[str, Any]:
        """Create entity node in graph"""
        queries = await self._get_queries()
        result = await self.session.run(
            queries["create_entity"],
            entity_id=entity_id,
            entity_type=entity_type,
            value=value,
            normalized_value=normalized_value,
            confidence=confidence,
            created_at=created_at.isoformat()
        )
        record = await result.single()
        return dict(record["e"]) if record else {}
    
    async def create_property(
        self,
        property_id: str,
        legal_description: str,
        jurisdiction: str,
        parcel_number: Optional[str],
        created_at: datetime
    ) -> Dict[str, Any]:
        """Create property node in graph"""
        queries = await self._get_queries()
        result = await self.session.run(
            queries["create_property"],
            property_id=property_id,
            legal_description=legal_description,
            jurisdiction=jurisdiction,
            parcel_number=parcel_number,
            created_at=created_at.isoformat()
        )
        record = await result.single()
        return dict(record["p"]) if record else {}
    
    async def create_transfer(
        self,
        transaction_id: str,
        grantor_id: str,
        grantee_id: str,
        property_id: str,
        transaction_date: datetime,
        transaction_type: str,
        document_id: str,
        consideration: Optional[float],
        recording_date: Optional[datetime]
    ) -> Dict[str, Any]:
        """Create ownership transfer relationship"""
        queries = await self._get_queries()
        result = await self.session.run(
            queries["create_transfer"],
            transaction_id=transaction_id,
            grantor_id=grantor_id,
            grantee_id=grantee_id,
            property_id=property_id,
            transaction_date=transaction_date.isoformat(),
            transaction_type=transaction_type,
            document_id=document_id,
            consideration=consideration,
            recording_date=recording_date.isoformat() if recording_date else None
        )
        record = await result.single()
        return dict(record["t"]) if record else {}
    
    async def create_encumbrance(
        self,
        encumbrance_id: str,
        creditor_id: str,
        debtor_id: str,
        property_id: str,
        encumbrance_type: str,
        status: str,
        recording_date: datetime,
        amount: Optional[float],
        priority: int,
        document_id: str
    ) -> Dict[str, Any]:
        """Create encumbrance relationship"""
        queries = await self._get_queries()
        result = await self.session.run(
            queries["create_encumbrance"],
            encumbrance_id=encumbrance_id,
            creditor_id=creditor_id,
            debtor_id=debtor_id,
            property_id=property_id,
            encumbrance_type=encumbrance_type,
            status=status,
            recording_date=recording_date.isoformat(),
            amount=amount,
            priority=priority,
            document_id=document_id
        )
        record = await result.single()
        return dict(record["e"]) if record else {}
    
    async def get_title_chain(self, property_id: str) -> List[Dict[str, Any]]:
        """Get complete title chain for a property"""
        queries = await self._get_queries()
        result = await self.session.run(
            queries["get_title_chain"],
            property_id=property_id
        )
        
        chain = []
        async for record in result:
            chain.append({
                "grantor": dict(record["grantor"]) if record["grantor"] else None,
                "transaction": dict(record["t"]) if record["t"] else None,
                "grantee": dict(record["grantee"]) if record["grantee"] else None
            })
        return chain
    
    async def get_current_owner(self, property_id: str) -> Optional[Dict[str, Any]]:
        """Get current owner of a property"""
        queries = await self._get_queries()
        result = await self.session.run(
            queries["get_current_owner"],
            property_id=property_id
        )
        record = await result.single()
        return dict(record["owner"]) if record else None
    
    async def get_encumbrances(self, property_id: str) -> List[Dict[str, Any]]:
        """Get all encumbrances for a property"""
        queries = await self._get_queries()
        result = await self.session.run(
            queries["get_encumbrances"],
            property_id=property_id
        )
        
        encumbrances = []
        async for record in result:
            encumbrances.append({
                "creditor": dict(record["creditor"]) if record["creditor"] else None,
                "encumbrance": dict(record["e"]) if record["e"] else None,
                "debtor": dict(record["debtor"]) if record["debtor"] else None
            })
        return encumbrances
    
    async def find_chain_breaks(self, property_id: str) -> List[Dict[str, Any]]:
        """Find breaks in the title chain"""
        queries = await self._get_queries()
        result = await self.session.run(
            queries["find_chain_breaks"],
            property_id=property_id
        )
        
        breaks = []
        async for record in result:
            breaks.append({
                "current_transaction": dict(record["current"]),
                "next_transaction": dict(record["next"])
            })
        return breaks
