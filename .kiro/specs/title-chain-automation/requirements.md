# Requirements Document

## Introduction

This document specifies requirements for an MCP-enabled automated title chain extraction and validation system. The system addresses the challenge of processing decades of historical property documents (deeds, mortgages, liens, easements, probate documents, surveys) that exist in inconsistent formats (PDF, scans, handwritten notes). The solution uses Agent-to-Agent (A2A) pipelines to automate document ingestion, data extraction, legal analysis, underwriting rules application, and risk scoring to generate comprehensive title chains, encumbrance lists, ownership histories, break-in-chain alerts, and missing document checklists.

## Glossary

- **Title_Chain_System**: The complete automated system for extracting and validating property title chains
- **Document_Ingestion_Agent**: MCP-enabled agent responsible for processing and extracting data from various document formats
- **OCR_Agent**: Agent that performs optical character recognition on scanned and handwritten documents
- **Legal_NLP_Agent**: Agent that applies natural language processing to extract legal entities, dates, and relationships from documents
- **Underwriting_Rules_Agent**: Agent that applies title insurance underwriting rules to validate title chain integrity
- **Risk_Scoring_Agent**: Agent that calculates risk scores based on identified issues and missing information
- **A2A_Pipeline**: Agent-to-Agent communication pipeline that orchestrates data flow between specialized agents
- **Title_Chain**: Chronological sequence of property ownership transfers and encumbrances
- **Encumbrance**: Legal claim or liability attached to property (mortgage, lien, easement, etc.)
- **Break_in_Chain**: Gap or inconsistency in the ownership transfer sequence
- **MCP**: Model Context Protocol for agent communication and data exchange

## Requirements

### Requirement 1

**User Story:** As a title examiner, I want the system to automatically ingest documents from multiple sources and formats, so that I can process historical records without manual data entry

#### Acceptance Criteria

1. WHEN a PDF document is submitted to the Document_Ingestion_Agent, THE Title_Chain_System SHALL extract text content with accuracy exceeding 95 percent for machine-printed text
2. WHEN a scanned handwritten document is submitted, THE Title_Chain_System SHALL route the document to the OCR_Agent for processing
3. WHEN a county record is received in any supported format, THE Title_Chain_System SHALL normalize the document metadata including document type, recording date, and jurisdiction
4. THE Title_Chain_System SHALL support ingestion of deed documents, mortgage documents, lien documents, easement documents, probate documents, and survey documents
5. WHEN document ingestion fails for any document, THE Title_Chain_System SHALL log the failure reason and create an entry in the missing documents checklist

### Requirement 2

**User Story:** As a title examiner, I want agents to collaborate through an A2A pipeline to process documents sequentially, so that each specialized agent can contribute its expertise to the analysis

#### Acceptance Criteria

1. WHEN the OCR_Agent completes text extraction, THE Title_Chain_System SHALL route the extracted text to the Legal_NLP_Agent within 2 seconds
2. WHEN the Legal_NLP_Agent completes entity extraction, THE Title_Chain_System SHALL route the structured data to the Underwriting_Rules_Agent within 2 seconds
3. WHEN the Underwriting_Rules_Agent completes validation, THE Title_Chain_System SHALL route the validation results to the Risk_Scoring_Agent within 2 seconds
4. THE Title_Chain_System SHALL maintain message ordering guarantees in the A2A_Pipeline to ensure sequential processing
5. IF any agent in the A2A_Pipeline fails to respond within 30 seconds, THEN THE Title_Chain_System SHALL retry the operation up to 3 times before escalating to error handling

### Requirement 3

**User Story:** As a title examiner, I want the system to extract legal entities and relationships from documents, so that I can understand ownership transfers and encumbrances without manual reading

#### Acceptance Criteria

1. WHEN the Legal_NLP_Agent processes a deed document, THE Title_Chain_System SHALL extract grantor names, grantee names, property legal description, transfer date, and consideration amount
2. WHEN the Legal_NLP_Agent processes a mortgage document, THE Title_Chain_System SHALL extract borrower names, lender names, loan amount, recording date, and property description
3. WHEN the Legal_NLP_Agent processes a lien document, THE Title_Chain_System SHALL extract creditor name, debtor name, lien amount, filing date, and lien type
4. THE Title_Chain_System SHALL normalize extracted dates to ISO 8601 format
5. THE Title_Chain_System SHALL assign confidence scores between 0 and 1 to each extracted entity based on extraction certainty

### Requirement 4

**User Story:** As a title examiner, I want the system to automatically generate a complete title chain, so that I can review the ownership history without manually assembling documents

#### Acceptance Criteria

1. WHEN all documents for a property are processed, THE Title_Chain_System SHALL construct a chronological title chain ordered by transaction date
2. THE Title_Chain_System SHALL include in the title chain each ownership transfer with grantor, grantee, transfer date, and document reference
3. THE Title_Chain_System SHALL include in the title chain each encumbrance with type, parties, amount, recording date, and current status
4. WHEN multiple documents reference the same transaction, THE Title_Chain_System SHALL consolidate the information into a single chain entry
5. THE Title_Chain_System SHALL generate the title chain output in JSON format and human-readable HTML format

### Requirement 5

**User Story:** As a title examiner, I want the system to identify potential breaks in the chain of title, so that I can investigate gaps before issuing a title policy

#### Acceptance Criteria

1. WHEN a grantee in one transaction does not match the grantor in the subsequent transaction, THE Title_Chain_System SHALL create a break-in-chain alert with severity level high
2. WHEN a gap exceeding 90 days exists between consecutive ownership transfers, THE Title_Chain_System SHALL create a break-in-chain alert with severity level medium
3. WHEN an encumbrance is recorded but no corresponding release is found, THE Title_Chain_System SHALL create a break-in-chain alert with severity level medium
4. WHEN a probate transfer occurs without supporting probate documents, THE Title_Chain_System SHALL create a break-in-chain alert with severity level high
5. THE Title_Chain_System SHALL include in each alert the affected parties, date range, document references, and recommended remediation actions

### Requirement 6

**User Story:** As a title examiner, I want the system to generate a comprehensive encumbrance list, so that I can identify all claims against the property

#### Acceptance Criteria

1. WHEN the title chain is complete, THE Title_Chain_System SHALL generate an encumbrance list containing all active mortgages, liens, easements, and restrictions
2. THE Title_Chain_System SHALL classify each encumbrance as active or released based on recorded release documents
3. THE Title_Chain_System SHALL calculate the total encumbrance amount by summing all active monetary claims
4. THE Title_Chain_System SHALL sort the encumbrance list by priority based on recording date
5. WHEN an encumbrance has ambiguous status, THE Title_Chain_System SHALL mark the encumbrance as requiring manual review

### Requirement 7

**User Story:** As a title underwriter, I want the system to apply underwriting rules to validate title chain integrity, so that I can identify insurability issues automatically

#### Acceptance Criteria

1. WHEN the Underwriting_Rules_Agent processes a title chain, THE Title_Chain_System SHALL validate that each transfer includes a valid legal description
2. WHEN the Underwriting_Rules_Agent processes a title chain, THE Title_Chain_System SHALL validate that each transfer includes proper consideration or statutory exception
3. WHEN the Underwriting_Rules_Agent detects a title defect, THE Title_Chain_System SHALL create a validation issue with defect type, affected documents, and severity level
4. THE Title_Chain_System SHALL apply jurisdiction-specific underwriting rules based on the property location
5. THE Title_Chain_System SHALL generate a validation report listing all identified issues with pass or fail status for insurability

### Requirement 8

**User Story:** As a title underwriter, I want the system to calculate risk scores for title chains, so that I can prioritize high-risk properties for detailed review

#### Acceptance Criteria

1. WHEN the Risk_Scoring_Agent processes validation results, THE Title_Chain_System SHALL calculate a risk score between 0 and 100 based on identified issues
2. THE Title_Chain_System SHALL weight break-in-chain alerts at 30 percent of the total risk score
3. THE Title_Chain_System SHALL weight missing documents at 25 percent of the total risk score
4. THE Title_Chain_System SHALL weight unresolved encumbrances at 25 percent of the total risk score
5. THE Title_Chain_System SHALL weight underwriting rule violations at 20 percent of the total risk score
6. WHEN the risk score exceeds 70, THE Title_Chain_System SHALL classify the property as high risk requiring senior underwriter review

### Requirement 9

**User Story:** As a title examiner, I want the system to generate a missing documents checklist, so that I can request additional records from county offices or parties

#### Acceptance Criteria

1. WHEN the title chain analysis is complete, THE Title_Chain_System SHALL identify expected documents that are not present in the document set
2. WHEN an encumbrance lacks a release document and the loan term has expired, THE Title_Chain_System SHALL add the release document to the missing documents checklist
3. WHEN a probate transfer is detected without supporting documents, THE Title_Chain_System SHALL add required probate documents to the missing documents checklist
4. THE Title_Chain_System SHALL include in each checklist item the document type, expected date range, related parties, and suggested source
5. THE Title_Chain_System SHALL prioritize the missing documents checklist by impact on title insurability

### Requirement 10

**User Story:** As a title company manager, I want the system to process documents faster than manual review, so that I can reduce turnaround time and operational costs

#### Acceptance Criteria

1. WHEN a property file contains fewer than 50 documents, THE Title_Chain_System SHALL complete full processing within 10 minutes
2. WHEN a property file contains between 50 and 200 documents, THE Title_Chain_System SHALL complete full processing within 30 minutes
3. THE Title_Chain_System SHALL process documents in parallel when dependencies allow
4. THE Title_Chain_System SHALL provide progress updates at 25 percent, 50 percent, 75 percent, and 100 percent completion
5. WHEN processing is complete, THE Title_Chain_System SHALL generate all outputs including title chain, encumbrance list, ownership history, alerts, and missing documents checklist
