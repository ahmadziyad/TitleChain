# End User Guide - Running and Testing the Complete Flow

This guide walks you through running and testing the Title Chain Automation System as an end user, from setup to generating a complete title chain report.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Step 1: Initial Setup](#step-1-initial-setup)
- [Step 2: Start the System](#step-2-start-the-system)
- [Step 3: Verify System is Running](#step-3-verify-system-is-running)
- [Step 4: Test the Complete Flow](#step-4-test-the-complete-flow)
- [Step 5: View Results](#step-5-view-results)
- [Step 6: Monitor Processing](#step-6-monitor-processing)
- [Troubleshooting](#troubleshooting)

## Prerequisites

### Required Software

1. **Docker Desktop** (Windows/Mac) or **Docker Engine** (Linux)
   - Download: https://www.docker.com/products/docker-desktop
   - Minimum version: 24.0+

2. **Docker Compose**
   - Included with Docker Desktop
   - Linux: Install separately

3. **Git** (to clone the repository)
   - Download: https://git-scm.com/downloads

4. **curl** or **Postman** (for API testing)
   - curl: Usually pre-installed
   - Postman: https://www.postman.com/downloads/

### System Requirements

- **CPU**: 8 cores minimum (16 recommended)
- **RAM**: 16GB minimum (32GB recommended)
- **Disk**: 50GB free space minimum
- **OS**: Windows 10+, macOS 10.15+, or Linux

## Step 1: Initial Setup

### 1.1 Clone the Repository

```bash
# Clone the repository
git clone <repository-url>
cd TitleChain

# Verify files are present
dir  # Windows
ls   # Linux/macOS
```

### 1.2 Create Environment File

```bash
# Copy the example environment file
copy .env.example .env  # Windows
cp .env.example .env    # Linux/macOS

# The default values in .env.example work for local testing
# No changes needed for initial testing
```

### 1.3 Verify Docker is Running

```bash
# Check Docker is running
docker --version
docker-compose --version

# Should show versions like:
# Docker version 24.0.x
# Docker Compose version 2.20.x
```

## Step 2: Start the System

### 2.1 Start Infrastructure Services First

```bash
# Start databases and message queue
docker-compose up -d rabbitmq postgres neo4j minio

# This starts:
# - RabbitMQ (message queue)
# - PostgreSQL (metadata database)
# - Neo4j (graph database)
# - MinIO (document storage)
```

### 2.2 Wait for Services to Initialize

```bash
# Wait 60 seconds for services to be ready
# Windows:
timeout /t 60

# Linux/macOS:
sleep 60

# Or check status manually:
docker-compose ps
```

Expected output:
```
NAME                    STATUS
title-chain-rabbitmq    Up (healthy)
title-chain-postgres    Up (healthy)
title-chain-neo4j       Up
title-chain-minio       Up (healthy)
```

### 2.3 Initialize Databases

```bash
# Run database migrations
docker-compose run --rm api alembic upgrade head

# Initialize Neo4j schema
docker-compose run --rm api python scripts/init_neo4j.py

# Initialize MinIO bucket
docker-compose run --rm api python scripts/init_databases.py
```

### 2.4 Start Application Services

```bash
# Start API and processing agents
docker-compose up -d api ocr-agent nlp-agent

# Wait 30 seconds for services to start
timeout /t 30  # Windows
sleep 30       # Linux/macOS
```

### 2.5 Verify All Services are Running

```bash
docker-compose ps

# Should show all services as "Up":
# - rabbitmq (Up, healthy)
# - postgres (Up, healthy)
# - neo4j (Up)
# - minio (Up, healthy)
# - api (Up)
# - ocr-agent (Up)
# - nlp-agent (Up)
```

## Step 3: Verify System is Running

### 3.1 Check API Health

```bash
# Test API health endpoint
curl http://localhost:8000/health

# Expected response:
# {
#   "status": "healthy",
#   "app": "Title Chain Automation System",
#   "version": "1.0.0",
#   "environment": "development"
# }
```

### 3.2 Open Swagger UI (Interactive API Documentation)

```bash
# Open in browser:
# Windows:
start http://localhost:8000/docs

# macOS:
open http://localhost:8000/docs

# Linux:
xdg-open http://localhost:8000/docs

# Or manually navigate to: http://localhost:8000/docs
```

You should see the interactive API documentation with all available endpoints.

### 3.3 Check Service Dashboards

**RabbitMQ Management UI:**
```
URL: http://localhost:15672
Username: admin
Password: admin123
```

**Neo4j Browser:**
```
URL: http://localhost:7474
Username: neo4j
Password: neo4j123
```

**MinIO Console:**
```
URL: http://localhost:9001
Username: minioadmin
Password: minioadmin123
```

## Step 4: Test the Complete Flow

### 4.1 Create a Test Property

```bash
# Create a property record
curl -X POST http://localhost:8000/api/properties \
  -H "Content-Type: application/json" \
  -d "{
    \"property_id\": \"TEST-PROP-001\",
    \"address\": \"123 Main Street\",
    \"city\": \"Springfield\",
    \"state\": \"IL\",
    \"zip_code\": \"62701\"
  }"

# Expected response:
# {
#   "property_id": "TEST-PROP-001",
#   "address": "123 Main Street",
#   "city": "Springfield",
#   "state": "IL",
#   "zip_code": "62701",
#   "created_at": "2024-01-15T10:30:00Z"
# }
```

**Or use Swagger UI:**
1. Go to http://localhost:8000/docs
2. Find `POST /api/properties`
3. Click "Try it out"
4. Enter the property data
5. Click "Execute"

### 4.2 Prepare Test Documents

Create a test documents folder:

```bash
# Create test data directory
mkdir test_data  # Windows/Linux/macOS

# Place your test PDF documents in this folder
# Or use sample documents if available in tests/fixtures/
```

**Sample document types needed:**
- Warranty Deed (deed_001.pdf)
- Mortgage (mortgage_001.pdf)
- Lien (lien_001.pdf)
- Release (release_001.pdf)

### 4.3 Upload Documents

**Option A: Using curl**

```bash
# Upload first document (Deed)
curl -X POST http://localhost:8000/api/documents/upload \
  -F "file=@test_data/deed_001.pdf" \
  -F "property_id=TEST-PROP-001" \
  -F "document_type=deed"

# Upload second document (Mortgage)
curl -X POST http://localhost:8000/api/documents/upload \
  -F "file=@test_data/mortgage_001.pdf" \
  -F "property_id=TEST-PROP-001" \
  -F "document_type=mortgage"

# Upload more documents as needed...
```

**Option B: Using Swagger UI**

1. Go to http://localhost:8000/docs
2. Find `POST /api/documents/upload`
3. Click "Try it out"
4. Click "Choose File" and select your PDF
5. Enter `property_id`: TEST-PROP-001
6. Enter `document_type`: deed (or mortgage, lien, etc.)
7. Click "Execute"

**Expected response for each upload:**
```json
{
  "document_id": "DOC-001",
  "property_id": "TEST-PROP-001",
  "filename": "deed_001.pdf",
  "document_type": "deed",
  "status": "uploaded",
  "uploaded_at": "2024-01-15T10:35:00Z"
}
```

### 4.4 Monitor Processing Progress

The system will automatically:
1. ✅ Upload document to storage (MinIO)
2. ✅ Send message to OCR agent
3. ✅ Extract text from document (OCR)
4. ✅ Send message to NLP agent
5. ✅ Extract entities (names, dates, amounts)
6. ✅ Build title chain graph
7. ✅ Generate alerts
8. ✅ Calculate risk score

**Check processing status:**

```bash
# Get document status
curl http://localhost:8000/api/documents/DOC-001/status

# Expected progression:
# "uploaded" → "ocr_processing" → "ocr_completed" → 
# "nlp_processing" → "nlp_completed" → "completed"
```

**Check property progress:**

```bash
# Get overall property progress
curl http://localhost:8000/api/properties/TEST-PROP-001/progress

# Expected response:
# {
#   "property_id": "TEST-PROP-001",
#   "total_documents": 4,
#   "completed_documents": 2,
#   "percentage": 50,
#   "status": "processing"
# }
```

**Watch logs in real-time:**

```bash
# Watch all logs
docker-compose logs -f

# Watch specific service
docker-compose logs -f ocr-agent
docker-compose logs -f nlp-agent
docker-compose logs -f api
```

## Step 5: View Results

### 5.1 Get Title Chain

Once processing is complete, retrieve the title chain:

```bash
# Get title chain in JSON format
curl http://localhost:8000/api/properties/TEST-PROP-001/title-chain

# Expected response:
# {
#   "property_id": "TEST-PROP-001",
#   "title_chain": [
#     {
#       "sequence": 1,
#       "date": "2020-01-15",
#       "document_type": "deed",
#       "grantor": "John Smith",
#       "grantee": "Jane Doe",
#       "consideration": "$250,000"
#     },
#     {
#       "sequence": 2,
#       "date": "2021-06-20",
#       "document_type": "mortgage",
#       "borrower": "Jane Doe",
#       "lender": "First National Bank",
#       "amount": "$200,000"
#     }
#   ]
# }
```

**Get HTML report:**

```bash
# Get title chain as HTML
curl http://localhost:8000/api/properties/TEST-PROP-001/title-chain?format=html > title_chain.html

# Open in browser
start title_chain.html  # Windows
open title_chain.html   # macOS
xdg-open title_chain.html  # Linux
```

### 5.2 View Alerts

```bash
# Get all alerts for the property
curl http://localhost:8000/api/properties/TEST-PROP-001/alerts

# Expected response:
# {
#   "property_id": "TEST-PROP-001",
#   "alerts": [
#     {
#       "alert_id": "ALERT-001",
#       "type": "break_in_chain",
#       "severity": "high",
#       "message": "Potential break in chain of title detected",
#       "details": "Gap of 120 days between transactions"
#     },
#     {
#       "alert_id": "ALERT-002",
#       "type": "unreleased_encumbrance",
#       "severity": "medium",
#       "message": "Unreleased mortgage found",
#       "details": "Mortgage from 2021-06-20 not released"
#     }
#   ]
# }
```

### 5.3 Get Risk Score

```bash
# Get risk assessment
curl http://localhost:8000/api/properties/TEST-PROP-001/risk-score

# Expected response:
# {
#   "property_id": "TEST-PROP-001",
#   "overall_risk_score": 65,
#   "risk_level": "medium",
#   "requires_senior_review": false,
#   "components": {
#     "break_in_chain_score": 20,
#     "missing_documents_score": 15,
#     "unresolved_encumbrances_score": 20,
#     "rule_violations_score": 10
#   },
#   "recommendations": [
#     "Investigate gap in chain of title",
#     "Obtain release for 2021 mortgage"
#   ]
# }
```

### 5.4 View in Neo4j Browser

Visualize the title chain graph:

1. Open Neo4j Browser: http://localhost:7474
2. Login: neo4j / neo4j123
3. Run query:

```cypher
// View property and all related entities
MATCH path = (p:Property {property_id: 'TEST-PROP-001'})-[*]-(e)
RETURN path
LIMIT 100
```

4. Click the graph visualization to explore relationships

### 5.5 View Documents in MinIO

1. Open MinIO Console: http://localhost:9001
2. Login: minioadmin / minioadmin123
3. Navigate to `title-documents` bucket
4. Browse uploaded documents

## Step 6: Monitor Processing

### 6.1 Check Queue Status

```bash
# View RabbitMQ queues
# Open: http://localhost:15672
# Navigate to "Queues" tab

# Or use command line:
docker exec title-chain-rabbitmq rabbitmqctl list_queues name messages
```

### 6.2 Check Database Records

**PostgreSQL:**

```bash
# Connect to database
docker exec -it title-chain-postgres psql -U postgres -d title_chain

# Check documents
SELECT document_id, property_id, processing_status, confidence 
FROM documents 
ORDER BY uploaded_at DESC 
LIMIT 10;

# Check entities
SELECT entity_id, entity_type, name, confidence 
FROM entities 
WHERE property_id = 'TEST-PROP-001';

# Exit
\q
```

**Neo4j:**

```bash
# Open Neo4j Browser: http://localhost:7474

# Check property nodes
MATCH (p:Property) RETURN p LIMIT 10;

# Check entities
MATCH (e:Entity) WHERE e.property_id = 'TEST-PROP-001' RETURN e;

# Check relationships
MATCH (p:Property {property_id: 'TEST-PROP-001'})-[r]->(e:Entity)
RETURN type(r), e.name, e.date
ORDER BY e.date;
```

### 6.3 Performance Metrics

```bash
# Get processing metrics
curl http://localhost:8000/api/properties/TEST-PROP-001/metrics

# Expected response:
# {
#   "property_id": "TEST-PROP-001",
#   "document_count": 4,
#   "processing_time_seconds": 180,
#   "average_time_per_document": 45,
#   "ocr_average_confidence": 0.97,
#   "nlp_average_confidence": 0.85
# }
```

## Complete Flow Example Script

Here's a complete script to test the entire flow:

```bash
#!/bin/bash
# complete_flow_test.sh

echo "=== Title Chain Automation - Complete Flow Test ==="

# 1. Create property
echo -e "\n1. Creating property..."
curl -X POST http://localhost:8000/api/properties \
  -H "Content-Type: application/json" \
  -d '{"property_id":"TEST-001","address":"123 Main St","city":"Springfield","state":"IL","zip_code":"62701"}'

# 2. Upload documents
echo -e "\n\n2. Uploading documents..."
for i in {1..5}; do
  echo "Uploading document $i..."
  curl -X POST http://localhost:8000/api/documents/upload \
    -F "file=@test_data/document_$i.pdf" \
    -F "property_id=TEST-001" \
    -F "document_type=deed"
  sleep 2
done

# 3. Wait for processing
echo -e "\n\n3. Waiting for processing (60 seconds)..."
sleep 60

# 4. Check progress
echo -e "\n\n4. Checking progress..."
curl http://localhost:8000/api/properties/TEST-001/progress

# 5. Get title chain
echo -e "\n\n5. Getting title chain..."
curl http://localhost:8000/api/properties/TEST-001/title-chain

# 6. Get alerts
echo -e "\n\n6. Getting alerts..."
curl http://localhost:8000/api/properties/TEST-001/alerts

# 7. Get risk score
echo -e "\n\n7. Getting risk score..."
curl http://localhost:8000/api/properties/TEST-001/risk-score

echo -e "\n\n=== Test Complete ==="
```

**Run the script:**

```bash
# Make executable (Linux/macOS)
chmod +x complete_flow_test.sh

# Run
./complete_flow_test.sh
```

## Troubleshooting

### Services Won't Start

```bash
# Check Docker is running
docker ps

# Check logs
docker-compose logs

# Restart services
docker-compose down
docker-compose up -d
```

### API Returns 500 Error

```bash
# Check API logs
docker-compose logs api

# Check database connection
docker-compose ps postgres

# Restart API
docker-compose restart api
```

### Documents Not Processing

```bash
# Check agent logs
docker-compose logs ocr-agent
docker-compose logs nlp-agent

# Check RabbitMQ
# Open: http://localhost:15672
# Check queue depths

# Restart agents
docker-compose restart ocr-agent nlp-agent
```

### Slow Processing

```bash
# Check resource usage
docker stats

# Scale up agents
docker-compose up -d --scale ocr-agent=2 --scale nlp-agent=2
```

### Can't Access Swagger UI

```bash
# Check API is running
docker-compose ps api

# Check port is not in use
netstat -ano | findstr :8000  # Windows
lsof -i :8000                 # Linux/macOS

# Try different port
# Edit docker-compose.yml: "8001:8000"
docker-compose up -d api
# Access: http://localhost:8001/docs
```

## Stopping the System

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (clean slate)
docker-compose down -v

# Stop but keep data
docker-compose stop
```

## Next Steps

- **Production Deployment**: See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)
- **Configuration**: See [docs/CONFIGURATION_GUIDE.md](docs/CONFIGURATION_GUIDE.md)
- **Testing**: See [docs/TESTING_GUIDE.md](docs/TESTING_GUIDE.md)
- **Operations**: See [docs/OPERATIONS.md](docs/OPERATIONS.md)

## Support

For issues or questions:
- Check [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)
- Review logs: `docker-compose logs`
- Check service status: `docker-compose ps`

---

**Happy Testing! 🎉**

For detailed documentation, see the [docs/](docs/) directory.
