# Design Document

## Overview

The Title Chain Automation System is an MCP-enabled, agent-based solution that automates the extraction, validation, and analysis of historical property documents. The system uses a microservices architecture with specialized agents communicating through an Agent-to-Agent (A2A) pipeline to process documents from ingestion through risk scoring.

### Key Design Principles

- **Agent Specialization**: Each agent focuses on a single domain (OCR, NLP, rules, scoring)
- **Asynchronous Processing**: Agents communicate via message queues for scalability
- **Idempotency**: All operations can be safely retried without side effects
- **Observability**: Comprehensive logging and tracing across the pipeline
- **Extensibility**: New document types and rules can be added without core changes

## Architecture

### High-Level Architecture

```mermaid
graph TB
    subgraph "Ingestion Layer"
        API[REST API Gateway]
        DI[Document Ingestion Agent]
    end
    
    subgraph "Processing Pipeline"
        OCR[OCR Agent]
        NLP[Legal NLP Agent]
        UW[Underwriting Rules Agent]
        RS[Risk Scoring Agent]
    end
    
    subgraph "Data Layer"
        DS[Document Store]
        MS[Metadata Store]
        CS[Chain Store]
    end
    
    subgraph "Output Layer"
        TG[Title Chain Generator]
        EG[Encumbrance List Generator]
        AG[Alert Generator]
        MG[Missing Docs Generator]
    end

    
    API --> DI
    DI --> OCR
    OCR --> NLP
    NLP --> UW
    UW --> RS
    
    DI --> DS
    OCR --> MS
    NLP --> MS
    UW --> MS
    RS --> CS
    
    CS --> TG
    CS --> EG
    CS --> AG
    CS --> MG
```

### Technology Stack

- **MCP Framework**: Custom MCP implementation for agent communication
- **Message Queue**: RabbitMQ or Apache Kafka for A2A pipeline
- **OCR Engine**: Tesseract OCR with custom training for legal documents
- **NLP Framework**: spaCy with custom legal entity recognition models
- **Document Storage**: S3-compatible object storage for original documents
- **Metadata Storage**: PostgreSQL for structured data and relationships
- **Chain Storage**: Graph database (Neo4j) for title chain relationships
- **API Framework**: FastAPI (Python) or Express (Node.js)
- **Containerization**: Docker with Kubernetes orchestration

## Components and Interfaces

### 1. Document Ingestion Agent

**Responsibility**: Accept documents from various sources, classify document types, and initiate processing pipeline

**Interfaces**:
```typescript
interface DocumentIngestionAgent {
  ingestDocument(file: File, metadata: DocumentMetadata): Promise<IngestionResult>
  classifyDocumentType(file: File): Promise<DocumentType>
  validateDocument(file: File): Promise<ValidationResult>
}

interface DocumentMetadata {
  propertyId: string
  jurisdiction: string
  submittedBy: string
  submittedAt: Date
  sourceSystem?: string
}

interface IngestionResult {
  documentId: string
  documentType: DocumentType
  status: 'queued' | 'processing' | 'failed'
  queuePosition: number
}
```

**Processing Logic**:
1. Receive document upload via REST API
2. Store original document in Document Store
3. Extract basic metadata (file type, size, page count)
4. Classify document type using ML classifier
5. Publish message to A2A pipeline for OCR processing
6. Return ingestion result to caller

### 2. OCR Agent

**Responsibility**: Extract text from scanned documents and handwritten notes

**Interfaces**:
```typescript
interface OCRAgent {
  extractText(documentId: string): Promise<OCRResult>
  processHandwritten(documentId: string): Promise<OCRResult>
  enhanceImage(image: Buffer): Promise<Buffer>
}

interface OCRResult {
  documentId: string
  extractedText: string
  confidence: number
  pageResults: PageOCRResult[]
  processingTime: number
}

interface PageOCRResult {
  pageNumber: number
  text: string
  confidence: number
  boundingBoxes: BoundingBox[]
}
```

**Processing Logic**:
1. Receive document from A2A pipeline
2. Retrieve document from Document Store
3. Preprocess images (deskew, denoise, enhance contrast)
4. Apply Tesseract OCR with legal document training data
5. For handwritten sections, use specialized handwriting recognition
6. Calculate confidence scores per page and overall
7. Store extracted text in Metadata Store
8. Publish message to Legal NLP Agent

### 3. Legal NLP Agent

**Responsibility**: Extract legal entities, dates, amounts, and relationships from document text

**Interfaces**:
```typescript
interface LegalNLPAgent {
  extractEntities(documentId: string, text: string): Promise<EntityExtractionResult>
  identifyRelationships(entities: Entity[]): Promise<Relationship[]>
  normalizeEntities(entities: Entity[]): Promise<Entity[]>
}

interface EntityExtractionResult {
  documentId: string
  entities: Entity[]
  relationships: Relationship[]
  confidence: number
}

interface Entity {
  type: 'person' | 'organization' | 'property' | 'date' | 'amount' | 'legal_description'
  value: string
  normalizedValue: string
  confidence: number
  position: TextPosition
}

interface Relationship {
  type: 'grantor' | 'grantee' | 'borrower' | 'lender' | 'creditor' | 'debtor'
  source: Entity
  target: Entity
  confidence: number
}
```

**Processing Logic**:
1. Receive OCR result from A2A pipeline
2. Load custom spaCy model trained on legal documents
3. Extract named entities (persons, organizations, properties)
4. Extract dates and normalize to ISO 8601
5. Extract monetary amounts and normalize to decimal
6. Extract legal descriptions using pattern matching
7. Identify relationships between entities based on document type
8. Store entities and relationships in Metadata Store
9. Publish message to Underwriting Rules Agent

### 4. Underwriting Rules Agent

**Responsibility**: Apply title insurance underwriting rules to validate title chain integrity

**Interfaces**:
```typescript
interface UnderwritingRulesAgent {
  validateDocument(documentId: string, entities: Entity[]): Promise<ValidationResult>
  applyJurisdictionRules(jurisdiction: string, chain: TitleChain): Promise<RuleResult[]>
  checkRequiredElements(documentType: DocumentType, entities: Entity[]): Promise<ElementCheck[]>
}

interface ValidationResult {
  documentId: string
  isValid: boolean
  issues: ValidationIssue[]
  appliedRules: string[]
}

interface ValidationIssue {
  ruleId: string
  severity: 'critical' | 'high' | 'medium' | 'low'
  description: string
  affectedEntities: string[]
  remediation: string
}
```

**Processing Logic**:
1. Receive entity extraction result from A2A pipeline
2. Load jurisdiction-specific underwriting rules
3. Validate required elements for document type (legal description, consideration, parties)
4. Check for common title defects (name variations, missing signatures, improper acknowledgments)
5. Validate chain continuity (grantee matches next grantor)
6. Identify potential title issues
7. Store validation results in Metadata Store
8. Publish message to Risk Scoring Agent

### 5. Risk Scoring Agent

**Responsibility**: Calculate risk scores based on identified issues and missing information

**Interfaces**:
```typescript
interface RiskScoringAgent {
  calculateRiskScore(propertyId: string): Promise<RiskScore>
  analyzeBreaksInChain(chain: TitleChain): Promise<BreakAnalysis>
  assessMissingDocuments(propertyId: string): Promise<MissingDocScore>
}

interface RiskScore {
  propertyId: string
  overallScore: number // 0-100
  breakInChainScore: number
  missingDocumentsScore: number
  unresolvedEncumbrancesScore: number
  ruleViolationsScore: number
  riskLevel: 'low' | 'medium' | 'high' | 'critical'
  requiresSeniorReview: boolean
}
```

**Processing Logic**:
1. Receive validation result from A2A pipeline
2. Retrieve all documents and validation results for property
3. Calculate break-in-chain score (30% weight)
4. Calculate missing documents score (25% weight)
5. Calculate unresolved encumbrances score (25% weight)
6. Calculate rule violations score (20% weight)
7. Compute overall risk score (0-100)
8. Determine risk level and review requirements
9. Store risk score in Chain Store
10. Trigger output generation

### 6. Title Chain Generator

**Responsibility**: Construct chronological title chain from processed documents

**Interfaces**:
```typescript
interface TitleChainGenerator {
  generateChain(propertyId: string): Promise<TitleChain>
  consolidateTransactions(transactions: Transaction[]): Promise<Transaction[]>
  exportChain(propertyId: string, format: 'json' | 'html' | 'pdf'): Promise<Buffer>
}

interface TitleChain {
  propertyId: string
  currentOwner: Entity
  transactions: Transaction[]
  encumbrances: Encumbrance[]
  generatedAt: Date
}

interface Transaction {
  transactionId: string
  date: Date
  type: 'deed' | 'mortgage' | 'lien' | 'release' | 'easement'
  grantor: Entity
  grantee: Entity
  consideration?: number
  documentReference: string
  legalDescription: string
}
```

### 7. Alert Generator

**Responsibility**: Generate break-in-chain alerts and other notifications

**Interfaces**:
```typescript
interface AlertGenerator {
  generateAlerts(propertyId: string): Promise<Alert[]>
  detectBreaksInChain(chain: TitleChain): Promise<Alert[]>
  detectUnreleasedEncumbrances(encumbrances: Encumbrance[]): Promise<Alert[]>
}

interface Alert {
  alertId: string
  propertyId: string
  severity: 'critical' | 'high' | 'medium' | 'low'
  type: 'break_in_chain' | 'missing_release' | 'probate_issue' | 'name_mismatch'
  description: string
  affectedParties: Entity[]
  dateRange: DateRange
  documentReferences: string[]
  remediation: string
}
```

## Data Models

### Document Model
```typescript
interface Document {
  documentId: string
  propertyId: string
  documentType: DocumentType
  originalFileName: string
  storageLocation: string
  uploadedAt: Date
  uploadedBy: string
  pageCount: number
  fileSize: number
  processingStatus: ProcessingStatus
  ocrResult?: OCRResult
  entities?: Entity[]
  validationResult?: ValidationResult
}

enum DocumentType {
  DEED = 'deed',
  MORTGAGE = 'mortgage',
  LIEN = 'lien',
  RELEASE = 'release',
  EASEMENT = 'easement',
  PROBATE = 'probate',
  SURVEY = 'survey',
  UNKNOWN = 'unknown'
}

enum ProcessingStatus {
  UPLOADED = 'uploaded',
  OCR_PROCESSING = 'ocr_processing',
  NLP_PROCESSING = 'nlp_processing',
  VALIDATION = 'validation',
  COMPLETED = 'completed',
  FAILED = 'failed'
}
```

### Property Model
```typescript
interface Property {
  propertyId: string
  legalDescription: string
  address?: Address
  jurisdiction: string
  parcelNumber?: string
  documents: string[] // document IDs
  currentOwner?: Entity
  titleChain?: TitleChain
  riskScore?: RiskScore
  createdAt: Date
  updatedAt: Date
}
```

### Encumbrance Model
```typescript
interface Encumbrance {
  encumbranceId: string
  propertyId: string
  type: 'mortgage' | 'lien' | 'easement' | 'restriction'
  status: 'active' | 'released' | 'unknown'
  recordingDate: Date
  releaseDate?: Date
  amount?: number
  priority: number
  creditor?: Entity
  debtor?: Entity
  documentReference: string
  requiresManualReview: boolean
}
```

## Error Handling

### Retry Strategy
- **Transient Failures**: Exponential backoff with jitter (1s, 2s, 4s)
- **Maximum Retries**: 3 attempts per agent
- **Dead Letter Queue**: Failed messages after max retries
- **Circuit Breaker**: Open circuit after 5 consecutive failures

### Error Categories
1. **Document Processing Errors**: OCR failures, corrupt files
2. **Agent Communication Errors**: Timeout, connection failures
3. **Validation Errors**: Missing required fields, invalid data
4. **System Errors**: Database failures, storage unavailable

### Error Response
```typescript
interface ErrorResponse {
  errorId: string
  errorType: ErrorType
  message: string
  documentId?: string
  propertyId?: string
  timestamp: Date
  retryable: boolean
  remediation?: string
}
```

## Testing Strategy

### Unit Testing
- Test each agent's core logic independently
- Mock external dependencies (storage, database, message queue)
- Test entity extraction accuracy with labeled dataset
- Test rule validation logic with known scenarios
- Target: 80% code coverage

### Integration Testing
- Test A2A pipeline message flow
- Test end-to-end document processing
- Test database transactions and rollbacks
- Test concurrent document processing
- Use test fixtures with sample documents

### Performance Testing
- Load test with 1000 concurrent documents
- Measure processing time for various document counts
- Test message queue throughput
- Identify bottlenecks in pipeline
- Target: <10 minutes for 50 documents

### Accuracy Testing
- Validate OCR accuracy against ground truth (target: >95%)
- Validate entity extraction precision and recall
- Test break-in-chain detection with known issues
- Validate risk scoring against manual underwriter assessments
- Use historical data with known outcomes

### End-to-End Testing
- Process complete property files from real cases
- Compare system output to manual examiner results
- Measure false positive and false negative rates
- Test missing document detection accuracy
- Validate alert generation relevance
