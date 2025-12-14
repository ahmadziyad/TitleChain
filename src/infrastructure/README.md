# MCP Framework and A2A Pipeline Infrastructure

This directory contains the implementation of the Model Context Protocol (MCP) framework and Agent-to-Agent (A2A) pipeline infrastructure for the Title Chain Automation System.

## Overview

The MCP framework provides a robust, scalable infrastructure for agent-based document processing with the following key features:

- **Message Protocol**: Standardized message format for agent communication
- **Message Queue**: RabbitMQ-based publish/subscribe pattern with retry and DLQ support
- **Base Agent**: Abstract base class for implementing specialized agents
- **Message Router**: Intelligent routing between pipeline stages
- **Distributed Tracing**: OpenTelemetry-based tracing and structured logging

## Components

### 1. MCP Protocol (`mcp_protocol.py`)

Defines the message protocol and schemas for agent communication.

**Key Classes:**
- `MCPMessage`: Base message structure with metadata and payload
- `MessageType`: Enum of message types in the pipeline
- `MessagePriority`: Priority levels for message processing
- Payload models for each message type (DocumentIngested, OCRCompleted, etc.)

**Example Usage:**
```python
from src.infrastructure import create_mcp_message, MessageType

message = create_mcp_message(
    message_type=MessageType.DOCUMENT_INGESTED,
    source_agent="ingestion_agent",
    payload={"document_id": "doc123", "property_id": "prop456"},
    priority=MessagePriority.HIGH
)
```

### 2. Message Queue (`message_queue.py`)

RabbitMQ wrapper implementing publish/subscribe patterns with advanced features.

**Features:**
- Automatic connection management with reconnection
- Dead letter queue (DLQ) for failed messages
- Exponential backoff retry logic
- Message priority support
- Prefetch control for load balancing

**Example Usage:**
```python
from src.infrastructure import message_queue

# Connect to RabbitMQ
await message_queue.connect()

# Publish message
await message_queue.publish(message)

# Subscribe to messages
await message_queue.subscribe(
    queue_name="ocr_queue",
    routing_keys=["document.ingested"],
    callback=process_message
)
```

### 3. Base Agent (`base_agent.py`)

Abstract base class for implementing specialized agents with lifecycle management.

**Features:**
- Start/stop lifecycle management
- Health check endpoint
- Automatic message handling with error tracking
- Retry logic integration
- Failure message publishing

**Example Usage:**
```python
from src.infrastructure import BaseAgent, MCPMessage, MessageType

class OCRAgent(BaseAgent):
    async def initialize(self):
        # Initialize OCR engine
        pass
    
    async def cleanup(self):
        # Cleanup resources
        pass
    
    async def process_message(self, message: MCPMessage):
        # Process document
        result = await self.perform_ocr(message.payload)
        
        # Publish result
        await self.publish_message(
            message_type=MessageType.OCR_COMPLETED,
            payload=result,
            correlation_id=message.correlation_id
        )

# Create and start agent
agent = OCRAgent("ocr_agent", message_queue, ["document.ingested"])
await agent.start()
```

### 4. Message Router (`message_router.py`)

Routes messages between agents based on message type and pipeline rules.

**Features:**
- Configurable routing rules
- Direct agent-to-agent routing
- Pipeline orchestration
- Progress tracking

**Example Usage:**
```python
from src.infrastructure import MessageRouter, PipelineOrchestrator

router = MessageRouter(message_queue)
orchestrator = PipelineOrchestrator(router)

# Start pipeline
await orchestrator.start_pipeline(initial_message)

# Check progress
progress = orchestrator.get_pipeline_progress(correlation_id)
```

### 5. Tracing and Logging (`tracing.py`)

Distributed tracing and structured logging infrastructure.

**Features:**
- OpenTelemetry integration
- Structured logging with structlog
- Message flow tracing
- Context propagation

**Example Usage:**
```python
from src.infrastructure import get_logger, add_log_context, TracingContext

logger = get_logger(__name__)

# Add context to logs
add_log_context(document_id="doc123", property_id="prop456")

# Log with context
logger.info("processing_document", status="started")

# Trace operations
with TracingContext("ocr_processing", {"document_id": "doc123"}):
    result = await perform_ocr()
```

## Pipeline Flow

The A2A pipeline follows this sequence:

1. **Document Ingestion** → `DOCUMENT_INGESTED` message
2. **OCR Agent** → `OCR_COMPLETED` message
3. **Legal NLP Agent** → `ENTITY_EXTRACTED` message
4. **Underwriting Rules Agent** → `VALIDATION_COMPLETED` message
5. **Risk Scoring Agent** → `RISK_SCORED` message
6. **Output Generation** → Final outputs

## Message Ordering Guarantees

The framework ensures sequential processing through:

- Correlation IDs linking related messages
- Single-threaded message processing per queue
- Pipeline state tracking
- Ordered message delivery in RabbitMQ

## Error Handling

### Retry Strategy
- Maximum 3 retries per message (configurable)
- Exponential backoff: 2s, 4s, 8s
- Failed messages sent to Dead Letter Queue after max retries

### Failure Messages
When processing fails, a `PROCESSING_FAILED` message is published with:
- Original message details
- Error type and message
- Retry count
- Retryable flag

## Configuration

Key settings in `src/config/settings.py`:

```python
# RabbitMQ
rabbitmq_host: str = "localhost"
rabbitmq_port: int = 5672
rabbitmq_exchange: str = "title_chain_exchange"

# Processing
max_retries: int = 3
retry_delay: int = 2  # seconds
processing_timeout: int = 300  # seconds

# Tracing
enable_tracing: bool = True
enable_metrics: bool = True
```

## Testing

Run tests with:
```bash
pytest tests/test_mcp_framework.py -v
```

## Requirements Mapping

This implementation satisfies the following requirements:

- **Requirement 2.1**: Agent-to-agent message routing within 2 seconds
- **Requirement 2.2**: Sequential processing through A2A pipeline
- **Requirement 2.3**: Message ordering guarantees
- **Requirement 2.4**: Retry logic with 30-second timeout and 3 retries
- **Requirement 2.5**: Distributed tracing and logging

## Next Steps

Future agents will extend `BaseAgent`:
- Document Ingestion Agent (Task 4)
- OCR Agent (Task 5)
- Legal NLP Agent (Task 6)
- Underwriting Rules Agent (Task 7)
- Risk Scoring Agent (Task 8)
