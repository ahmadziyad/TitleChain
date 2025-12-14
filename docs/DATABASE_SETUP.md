# Database Setup Guide

This document describes the data models and storage layer for the Title Chain Automation System.

## Overview

The system uses two databases:
- **PostgreSQL**: Stores structured metadata (documents, entities, relationships, validation results)
- **Neo4j**: Stores title chain graph (entities as nodes, transactions as edges)

## Data Models

### Core Models

1. **Document**: Uploaded property documents (deeds, mortgages, liens, etc.)
2. **Property**: Real estate properties with legal descriptions
3. **Entity**: Extracted entities (persons, organizations, dates, amounts)
4. **Relationship**: Relationships between entities (grantor-grantee, borrower-lender)
5. **Transaction**: Ownership transfers and property transactions
6. **Encumbrance**: Claims against property (mortgages, liens, easements)
7. **ValidationResult**: Underwriting validation results
8. **ValidationIssue**: Specific validation issues identified

## PostgreSQL Schema

### Tables

- `properties`: Property records with legal descriptions and addresses
- `documents`: Document metadata and processing status
- `entities`: Extracted entities from documents
- `relationships`: Entity relationships
- `transactions`: Property transactions
- `encumbrances`: Property encumbrances
- `validation_results`: Validation results for documents
- `validation_issues`: Specific validation issues

### Indexes

- Property jurisdiction and parcel number
- Document property_id
- Entity document_id
- Transaction property_id and transaction_date
- Encumbrance property_id and recording_date

## Neo4j Graph Schema

### Nodes

- **Entity**: Persons and organizations involved in transactions
  - Properties: entity_id, entity_type, value, normalized_value, confidence
- **Property**: Real estate properties
  - Properties: property_id, legal_description, jurisdiction, parcel_number

### Relationships

- **TRANSFERRED**: Ownership transfer from grantor to grantee
  - Properties: transaction_id, transaction_date, transaction_type, document_id, consideration
- **OWNS**: Current ownership relationship
- **ENCUMBERS**: Encumbrance on property
  - Properties: encumbrance_id, encumbrance_type, status, recording_date, amount, priority
- **SUBJECT_TO**: Debtor subject to encumbrance

### Constraints and Indexes

- Unique constraint on entity_id
- Unique constraint on property_id
- Index on entity_type
- Index on entity normalized_value
- Index on transaction_date
- Index on property jurisdiction

## Repository Pattern

All database access uses the repository pattern for clean separation of concerns:

### PostgreSQL Repositories

- `DocumentRepository`: CRUD operations for documents
- `PropertyRepository`: CRUD operations for properties
- `EntityRepository`: CRUD operations for entities
- `TransactionRepository`: CRUD operations for transactions
- `EncumbranceRepository`: CRUD operations for encumbrances
- `ValidationResultRepository`: CRUD operations for validation results

### Neo4j Repository

- `Neo4jRepository`: Graph operations for title chain
  - Create entities and properties
  - Create transfer and encumbrance relationships
  - Query title chains
  - Find chain breaks

## Database Initialization

### Using Docker Compose

```bash
# Start all services (PostgreSQL, Neo4j, RabbitMQ, MinIO)
docker-compose up -d

# Initialize databases
python scripts/init_databases.py
```

### Manual Setup

#### PostgreSQL

```bash
# Run migrations
alembic upgrade head

# Or initialize directly
python scripts/init_databases.py
```

#### Neo4j

```bash
# Initialize Neo4j schema
python scripts/init_neo4j.py

# Or use the combined script
python scripts/init_databases.py
```

## Database Migrations

The system uses Alembic for PostgreSQL schema migrations.

### Create a new migration

```bash
alembic revision --autogenerate -m "description of changes"
```

### Apply migrations

```bash
# Upgrade to latest
alembic upgrade head

# Upgrade to specific revision
alembic upgrade <revision_id>

# Downgrade one revision
alembic downgrade -1
```

### View migration history

```bash
alembic history
alembic current
```

## Connection Configuration

Database connections are configured via environment variables:

### PostgreSQL
```
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=title_chain
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres123
```

### Neo4j
```
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=neo4j123
NEO4J_DATABASE=neo4j
```

## Usage Examples

### PostgreSQL Repository Usage

```python
from src.infrastructure.database import get_db_session
from src.repositories import DocumentRepository, PropertyRepository

async with get_db_session() as session:
    # Create repositories
    doc_repo = DocumentRepository(session)
    prop_repo = PropertyRepository(session)
    
    # Create a property
    property = await prop_repo.create(
        property_id="prop-123",
        legal_description="Lot 1, Block 2, Example Subdivision",
        jurisdiction="Travis County, TX"
    )
    
    # Create a document
    document = await doc_repo.create(
        document_id="doc-456",
        property_id="prop-123",
        document_type="deed",
        original_filename="deed.pdf",
        storage_location="s3://bucket/deed.pdf",
        uploaded_at=datetime.utcnow(),
        uploaded_by="user@example.com",
        page_count=5,
        file_size=1024000,
        processing_status="uploaded"
    )
    
    # Query documents
    docs = await doc_repo.get_by_property_id("prop-123")
```

### Neo4j Repository Usage

```python
from src.infrastructure.database import get_neo4j_session
from src.repositories import Neo4jRepository

async with get_neo4j_session() as session:
    repo = Neo4jRepository(session)
    
    # Create entities
    await repo.create_entity(
        entity_id="entity-1",
        entity_type="person",
        value="John Doe",
        normalized_value="john doe",
        confidence=0.95,
        created_at=datetime.utcnow()
    )
    
    # Create property
    await repo.create_property(
        property_id="prop-123",
        legal_description="Lot 1, Block 2",
        jurisdiction="Travis County, TX",
        parcel_number="12345",
        created_at=datetime.utcnow()
    )
    
    # Create transfer
    await repo.create_transfer(
        transaction_id="trans-1",
        grantor_id="entity-1",
        grantee_id="entity-2",
        property_id="prop-123",
        transaction_date=datetime.utcnow(),
        transaction_type="deed",
        document_id="doc-456",
        consideration=250000.0,
        recording_date=datetime.utcnow()
    )
    
    # Query title chain
    chain = await repo.get_title_chain("prop-123")
```

## Requirements Mapping

This implementation satisfies the following requirements:

- **Requirement 1.3**: Document metadata normalization and storage
- **Requirement 3.1**: Entity extraction and storage
- **Requirement 3.2**: Relationship identification and storage
- **Requirement 4.1**: Title chain construction from stored data
- **Requirement 6.1**: Encumbrance tracking and storage
