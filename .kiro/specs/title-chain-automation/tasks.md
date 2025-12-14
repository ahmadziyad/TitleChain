# Implementation Plan

- [x] 1. Set up project structure and core infrastructure





  - Create directory structure for agents, services, models, and API components
  - Initialize package.json/requirements.txt with core dependencies (FastAPI/Express, RabbitMQ client, PostgreSQL client, Neo4j driver)
  - Configure Docker Compose for local development (message queue, databases, storage)
  - Set up environment configuration management
  - _Requirements: 10.3, 10.4_

- [x] 2. Implement MCP framework and A2A pipeline infrastructure





  - Create MCP message protocol definitions and schemas
  - Implement message queue wrapper with publish/subscribe patterns
  - Create base agent class with lifecycle management (start, stop, health check)
  - Implement message routing logic with retry and dead letter queue support
  - Add distributed tracing and logging infrastructure
  - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5_
-

- [x] 3. Implement data models and storage layer




  - Define TypeScript interfaces or Python dataclasses for Document, Property, Entity, Transaction, Encumbrance models
  - Create PostgreSQL schema for metadata storage (documents, entities, relationships, validation results)
  - Create Neo4j schema for title chain graph (nodes: entities, edges: transactions)
  - Implement repository pattern for database access with CRUD operations
  - Add database migration scripts
  - _Requirements: 1.3, 3.1, 3.2, 4.1, 6.1_

- [x] 4. Implement Document Ingestion Agent





- [x] 4.1 Create REST API endpoints for document upload


  - Implement POST /api/properties/{propertyId}/documents endpoint with multipart file upload
  - Add request validation for file type, size limits, and metadata
  - Implement document classification ML model or rule-based classifier
  - _Requirements: 1.1, 1.2, 1.3_

- [x] 4.2 Implement document storage and metadata extraction







  - Integrate S3-compatible storage client for document persistence
  - Extract basic metadata (file type, page count, file size)
  - Store document record in PostgreSQL with status tracking
  - _Requirements: 1.3, 1.4_
- [x] 4.3 Implement pipeline initiation logic




- [x] 4.3 Implement pipeline initiation logic



  - Publish document ingestion message to A2A pipeline
  - Implement error handling for storage failures with missing document checklist entry
  - Add progress tracking for document processing status
  - _Requirements: 1.5, 2.1, 10.4_

- [x] 5. Implement OCR Agent






- [x] 5.1 Create OCR processing service




  - Integrate Tesseract OCR library with Python wrapper
  - Implement image preprocessing (deskew, denoise, contrast enhancement)
  - Create page-by-page OCR processing with confidence scoring
  - _Requirements: 1.1, 1.2_

- [x] 5.2 Implement handwritten text recognition




  - Integrate specialized handwriting recognition model or service
  - Route handwritten sections to appropriate OCR engine
  - Combine machine-printed and handwritten text results
  - _Requirements: 1.2_

- [x] 5.3 Create OCR agent message handler






  - Subscribe to document ingestion messages from A2A pipeline
  - Process documents and store OCR results in Metadata Store
  - Publish OCR completion message to Legal NLP Agent
  - Implement retry logic for OCR failures
  - _Requirements: 2.1, 2.2, 2.5_

- [x] 5.4 Write unit tests for OCR accuracy













  - Create test fixtures with sample scanned documents
  - Test OCR accuracy against ground truth (target >95%)
  - Test confidence score calculation
  - _Requirements: 1.1_
-

- [x] 6. Implement Legal NLP Agent







- [x] 6.1 Create custom spaCy NLP model for legal documents




  - Train or fine-tune spaCy model with legal entity types (person, organization, property, date, amount, legal_description)
  - Implement custom entity recognition patterns for legal terminology
  - Add entity normalization logic (date formats, name variations, amounts)
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5_

- [x] 6.2 Implement entity extraction service




  - Create entity extraction pipeline using trained spaCy model
  - Extract and classify entities from OCR text
  - Calculate confidence scores for each extracted entity
  - Normalize extracted dates to ISO 8601 format
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5_

- [x] 6.3 Implement relationship identification




  - Create relationship extraction logic based on document type
  - Identify grantor-grantee relationships in deeds
  - Identify borrower-lender relationships in mortgages
  - Identify creditor-debtor relationships in liens
  - _Requirements: 3.1, 3.2, 3.3_

- [x] 6.4 Create NLP agent message handler




  - Subscribe to OCR completion messages from A2A pipeline
  - Process text and store entities and relationships in Metadata Store
  - Publish entity extraction completion message to Underwriting Rules Agent
  - _Requirements: 2.2, 2.3_

- [ ]* 6.5 Write unit tests for entity extraction
  - Test entity extraction precision and recall with labeled dataset
  - Test relationship identification accuracy
  - Test date normalization edge cases
  - _Requirements: 3.4, 3.5_
-

- [ ] 7. Implement Underwriting Rules Agent




- [ ] 7.1 Create underwriting rules engine
  - Define rule schema for validation rules (condition, action, severity)
  - Implement rule evaluation engine with jurisdiction-specific rules
  - Create rules for required elements validation (legal description, consideration, parties)
  - Create rules for chain continuity validation (grantee matches next grantor)
  - _Requirements: 7.1, 7.2, 7.3, 7.4_

- [ ] 7.2 Implement jurisdiction-specific rule sets


  - Create rule configuration files for different jurisdictions
  - Load jurisdiction rules based on property location
  - Apply jurisdiction-specific validation logic
  - _Requirements: 7.4_

- [ ] 7.3 Create validation issue tracking


  - Generate validation issues with severity levels
  - Create remediation recommendations for common issues
  - Store validation results in Metadata Store
  - _Requirements: 7.3, 7.5_

- [ ] 7.4 Create underwriting agent message handler


  - Subscribe to entity extraction completion messages from A2A pipeline
  - Apply validation rules and generate validation results
  - Publish validation completion message to Risk Scoring Agent
  - _Requirements: 2.3, 2.4_

- [ ] 7.5 Write unit tests for rule validation



  - Test rule evaluation with known valid and invalid scenarios
  - Test jurisdiction-specific rule application
  - Test validation issue generation
  - _Requirements: 7.1, 7.2, 7.3_

- [ ] 8. Implement Risk Scoring Agent


- [ ] 8.1 Create risk scoring calculation engine


  - Implement break-in-chain score calculation (30% weight)
  - Implement missing documents score calculation (25% weight)
  - Implement unresolved encumbrances score calculation (25% weight)
  - Implement rule violations score calculation (20% weight)
  - Calculate overall risk score (0-100) from weighted components
  - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5_

- [ ] 8.2 Implement risk level classification


  - Classify risk level based on score thresholds (low: 0-30, medium: 31-50, high: 51-70, critical: 71-100)
  - Determine senior review requirement (score > 70)
  - _Requirements: 8.6_

- [ ] 8.3 Create risk scoring agent message handler


  - Subscribe to validation completion messages from A2A pipeline
  - Calculate risk scores and store in Chain Store
  - Trigger output generation after risk scoring completion
  - _Requirements: 2.4, 8.1_

- [ ] 8.4 Write unit tests for risk scoring





  - Test weighted score calculation with various input scenarios
  - Test risk level classification thresholds
  - Test senior review flag logic
  - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6_

- [ ] 9. Implement Title Chain Generator


- [ ] 9.1 Create title chain construction logic


  - Query all processed documents and entities for a property from Neo4j
  - Sort transactions chronologically by transaction date
  - Consolidate duplicate transaction entries
  - Build title chain graph with ownership transfers and encumbrances
  - _Requirements: 4.1, 4.2, 4.3, 4.4_

- [ ] 9.2 Implement title chain export formats
  - Generate JSON format output with complete title chain data
  - Generate HTML format output with human-readable presentation
  - Add CSS styling for HTML output
  - _Requirements: 4.5_

- [ ] 9.3 Create title chain API endpoints
  - Implement GET /api/properties/{propertyId}/title-chain endpoint
  - Support format query parameter (json, html)
  - Add caching for generated title chains
  - _Requirements: 4.5_

- [ ]* 9.4 Write integration tests for title chain generation
  - Test chain construction with sample property data
  - Test transaction consolidation logic
  - Test export format generation
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_

- [ ] 10. Implement Alert Generator
- [ ] 10.1 Create break-in-chain detection logic
  - Detect grantee-grantor mismatches between consecutive transactions (high severity)
  - Detect gaps exceeding 90 days between transfers (medium severity)
  - Detect probate transfers without supporting documents (high severity)
  - _Requirements: 5.1, 5.2, 5.4_

- [ ] 10.2 Create encumbrance alert logic
  - Detect unreleased encumbrances without release documents (medium severity)
  - Calculate expected release dates based on loan terms
  - _Requirements: 5.3_

- [ ] 10.3 Implement alert generation and storage
  - Generate alerts with severity, description, affected parties, date range, and remediation
  - Store alerts in Metadata Store linked to property
  - _Requirements: 5.5_

- [ ] 10.4 Create alerts API endpoint
  - Implement GET /api/properties/{propertyId}/alerts endpoint
  - Support filtering by severity level
  - _Requirements: 5.5_

- [ ]* 10.5 Write unit tests for alert detection
  - Test break-in-chain detection with known scenarios
  - Test unreleased encumbrance detection
  - Test alert severity assignment
  - _Requirements: 5.1, 5.2, 5.3, 5.4_

- [ ] 11. Implement Encumbrance List Generator
- [ ] 11.1 Create encumbrance extraction and classification
  - Query all encumbrance-related documents (mortgages, liens, easements)
  - Classify encumbrance status (active, released) based on release documents
  - Calculate priority based on recording dates
  - _Requirements: 6.1, 6.2, 6.4_

- [ ] 11.2 Implement encumbrance calculations
  - Calculate total encumbrance amount from active monetary claims
  - Flag ambiguous encumbrances for manual review
  - _Requirements: 6.3, 6.5_

- [ ] 11.3 Create encumbrance list API endpoint
  - Implement GET /api/properties/{propertyId}/encumbrances endpoint
  - Return sorted encumbrance list by priority
  - _Requirements: 6.4_

- [ ]* 11.4 Write unit tests for encumbrance list generation
  - Test encumbrance status classification
  - Test priority sorting
  - Test total amount calculation
  - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5_

- [ ] 12. Implement Missing Documents Generator
- [ ] 12.1 Create missing document detection logic
  - Identify expected documents based on document type patterns
  - Detect missing release documents for expired encumbrances
  - Detect missing probate documents for probate transfers
  - _Requirements: 9.1, 9.2, 9.3_

- [ ] 12.2 Implement missing documents checklist
  - Generate checklist items with document type, expected date range, related parties, and suggested source
  - Prioritize checklist by impact on title insurability
  - _Requirements: 9.4, 9.5_

- [ ] 12.3 Create missing documents API endpoint
  - Implement GET /api/properties/{propertyId}/missing-documents endpoint
  - Return prioritized checklist
  - _Requirements: 9.4, 9.5_

- [ ]* 12.4 Write unit tests for missing document detection
  - Test missing release document detection
  - Test missing probate document detection
  - Test checklist prioritization
  - _Requirements: 9.2, 9.3, 9.5_

- [ ] 13. Implement ownership history generator
- [ ] 13.1 Create ownership history extraction
  - Extract ownership transfer sequence from title chain
  - Include grantor, grantee, transfer date, and document reference for each transfer
  - Format ownership history in chronological order
  - _Requirements: 4.1, 4.2_

- [ ] 13.2 Create ownership history API endpoint



  - Implement GET /api/properties/{propertyId}/ownership-history endpoint
  - Support JSON and HTML formats
  - _Requirements: 4.5_

- [x] 14. Implement performance optimizations and monitoring





- [x] 14.1 Add parallel processing capabilities


  - Implement concurrent document processing for independent documents
  - Add worker pool for agent processing
  - _Requirements: 10.3_

- [x] 14.2 Implement progress tracking


  - Create progress tracking service with percentage completion
  - Emit progress updates at 25%, 50%, 75%, 100% completion
  - Add WebSocket or SSE endpoint for real-time progress updates
  - _Requirements: 10.4_


- [x] 14.3 Add performance monitoring

  - Implement processing time tracking per document and per property
  - Add metrics collection for agent processing times
  - Create performance dashboard or logging
  - _Requirements: 10.1, 10.2_

- [ ] 14.4 Write performance tests






  - Test processing time for <50 documents (target: <10 minutes)
  - Test processing time for 50-200 documents (target: <30 minutes)
  - Test parallel processing efficiency
  - _Requirements: 10.1, 10.2, 10.3_

- [ ] 15. Implement comprehensive API and integration layer
- [ ] 15.1 Create main API gateway
  - Implement property creation endpoint POST /api/properties
  - Implement property retrieval endpoint GET /api/properties/{propertyId}
  - Add authentication and authorization middleware
  - _Requirements: 1.3, 4.1_

- [ ] 15.2 Create batch processing endpoints
  - Implement batch document upload endpoint POST /api/properties/{propertyId}/documents/batch
  - Add batch status tracking
  - _Requirements: 10.3_

- [ ] 15.3 Implement API documentation
  - Generate OpenAPI/Swagger documentation
  - Add example requests and responses
  - _Requirements: All_

- [ ]* 15.4 Write API integration tests
  - Test end-to-end document processing flow
  - Test error handling and retry logic
  - Test concurrent request handling
  - _Requirements: 2.5, 10.3_
-

- [x] 16. Create deployment configuration and documentation



- [x] 16.1 Create production Docker configuration


  - Create production Dockerfiles for each agent
  - Create Kubernetes deployment manifests
  - Configure resource limits and health checks
  - _Requirements: 10.1, 10.2_



- [x] 16.2 Create deployment documentation





  - Document environment variables and configuration
  - Document deployment steps and prerequisites
  - Create troubleshooting guide
  - _Requirements: All_
