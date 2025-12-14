# Configuration Guide

This guide provides comprehensive information on configuring the Title Chain Automation System for different deployment scenarios.

## Table of Contents

- [Overview](#overview)
- [Configuration Methods](#configuration-methods)
- [Quick Start Configurations](#quick-start-configurations)
- [Service-Specific Configuration](#service-specific-configuration)
- [Performance Tuning](#performance-tuning)
- [Security Hardening](#security-hardening)
- [High Availability Configuration](#high-availability-configuration)
- [Monitoring and Observability](#monitoring-and-observability)

## Overview

The Title Chain Automation System uses a layered configuration approach:

1. **Environment Variables**: Primary configuration method
2. **Configuration Files**: Docker Compose and Kubernetes manifests
3. **Runtime Configuration**: Database-stored settings
4. **Default Values**: Fallback values in code

### Configuration Hierarchy

```
Runtime Config (highest priority)
    ↓
Environment Variables
    ↓
Configuration Files
    ↓
Default Values (lowest priority)
```

## Configuration Methods

### Environment Variables

Primary method for all deployments. See [ENVIRONMENT_VARIABLES.md](ENVIRONMENT_VARIABLES.md) for complete reference.

**Location**:
- Development: `.env`
- Production: `.env.production`
- Kubernetes: ConfigMaps and Secrets

**Example**:
```bash
# Create from template
cp .env.production.example .env.production

# Edit with your values
nano .env.production
```

### Docker Compose Configuration

**File**: `docker-compose.prod.yml`

**Key Sections**:
- Service definitions
- Resource limits
- Health checks
- Network configuration
- Volume mounts

**Example Customization**:
```yaml
services:
  ocr-agent:
    deploy:
      replicas: 4  # Scale to 4 instances
      resources:
        limits:
          cpus: '4.0'  # Increase CPU
          memory: 4G   # Increase memory
```

### Kubernetes Configuration

**Files**: `k8s/*.yaml`

**Key Components**:
- ConfigMaps: Non-sensitive configuration
- Secrets: Sensitive credentials
- Deployments: Service definitions
- Services: Network endpoints
- Ingress: External access

**Example Customization**:
```yaml
# k8s/api-deployment.yaml
spec:
  replicas: 5  # Scale to 5 instances
  template:
    spec:
      containers:
      - name: api
        resources:
          limits:
            memory: "2Gi"
            cpu: "2000m"
```

## Quick Start Configurations

### Development Configuration

**Purpose**: Local development and testing

**Characteristics**:
- Minimal security
- Verbose logging
- Debug mode enabled
- Default passwords acceptable
- Single instance services

**Setup**:
```bash
# Use development environment file
cp .env.example .env

# Start services
docker-compose up -d

# Verify
curl http://localhost:8000/health
```

**Key Settings**:
```bash
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG
MAX_WORKERS=2
```

### Staging Configuration

**Purpose**: Pre-production testing

**Characteristics**:
- Production-like setup
- Enhanced logging
- Strong passwords
- Multiple instances
- Performance monitoring

**Setup**:
```bash
# Create staging environment
cp .env.production.example .env.staging

# Update passwords
nano .env.staging

# Deploy
docker-compose -f docker-compose.prod.yml up -d
```

**Key Settings**:
```bash
ENVIRONMENT=staging
DEBUG=false
LOG_LEVEL=INFO
MAX_WORKERS=4
ENABLE_TRACING=true
ENABLE_METRICS=true
```

### Production Configuration

**Purpose**: Live production deployment

**Characteristics**:
- Maximum security
- Minimal logging
- Strong passwords required
- High availability
- Auto-scaling
- Monitoring and alerting

**Setup**:
```bash
# Create production environment
cp .env.production.example .env.production

# Generate strong passwords
for i in {1..5}; do openssl rand -base64 32; done

# Update all CHANGE_ME values
nano .env.production

# Deploy
docker-compose -f docker-compose.prod.yml up -d
```

**Key Settings**:
```bash
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=WARNING
MAX_WORKERS=8
MINIO_SECURE=true
ENABLE_TRACING=true
ENABLE_METRICS=true
```

## Service-Specific Configuration

### API Service Configuration

**Purpose**: Configure REST API behavior

**Key Settings**:
```bash
# Binding
API_HOST=0.0.0.0
API_PORT=8000
API_PREFIX=/api

# Security
SECRET_KEY=<strong-random-key>
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Performance
MAX_WORKERS=4
```

**Resource Allocation**:
```yaml
# Docker Compose
deploy:
  resources:
    limits:
      cpus: '1.0'
      memory: 1G
    reservations:
      cpus: '0.25'
      memory: 512M
```

**Scaling Recommendations**:
- Small load (<100 req/min): 1-2 instances
- Medium load (100-500 req/min): 3-5 instances
- High load (>500 req/min): 5-10 instances

### OCR Agent Configuration

**Purpose**: Configure OCR processing (Requirement 1.1)

**Key Settings**:
```bash
# OCR Engine
TESSERACT_PATH=/usr/bin/tesseract
OCR_LANGUAGE=eng
OCR_CONFIDENCE_THRESHOLD=0.95

# Processing
MAX_WORKERS=4
PROCESSING_TIMEOUT=300
```

**Resource Allocation**:
```yaml
# Docker Compose
deploy:
  replicas: 2
  resources:
    limits:
      cpus: '2.0'
      memory: 2G
```

**Performance Tuning**:
- CPU-intensive: Allocate more CPU cores
- Memory-intensive: Increase memory for large documents
- Parallel processing: Scale replicas based on queue depth

**Scaling Recommendations**:
- Light load (<50 docs/hour): 1-2 instances
- Medium load (50-200 docs/hour): 2-4 instances
- Heavy load (>200 docs/hour): 4-8 instances

### NLP Agent Configuration

**Purpose**: Configure entity extraction (Requirements 3.1-3.5)

**Key Settings**:
```bash
# NLP Model
SPACY_MODEL=en_core_web_lg
NLP_CONFIDENCE_THRESHOLD=0.80

# Processing
MAX_WORKERS=4
PROCESSING_TIMEOUT=300
```

**Resource Allocation**:
```yaml
# Docker Compose
deploy:
  replicas: 2
  resources:
    limits:
      cpus: '2.0'
      memory: 4G  # Large model requires more memory
```

**Model Selection**:
- `en_core_web_sm`: Faster, less accurate (512MB RAM)
- `en_core_web_md`: Balanced (1GB RAM)
- `en_core_web_lg`: Slower, more accurate (2GB RAM)

**Scaling Recommendations**:
- Light load: 1-2 instances with small model
- Medium load: 2-3 instances with medium model
- Heavy load: 3-6 instances with large model

### RabbitMQ Configuration

**Purpose**: Configure message queue (Requirements 2.1-2.5)

**Key Settings**:
```bash
RABBITMQ_HOST=rabbitmq
RABBITMQ_PORT=5672
RABBITMQ_USER=admin
RABBITMQ_PASSWORD=<strong-password>
RABBITMQ_EXCHANGE=title_chain_exchange
```

**Resource Allocation**:
```yaml
deploy:
  resources:
    limits:
      cpus: '1.0'
      memory: 1G
```

**Advanced Configuration**:
```bash
# Message TTL (time to live)
RABBITMQ_MESSAGE_TTL=3600000  # 1 hour in milliseconds

# Queue length limit
RABBITMQ_MAX_LENGTH=10000

# Prefetch count
RABBITMQ_PREFETCH_COUNT=10
```

### PostgreSQL Configuration

**Purpose**: Configure metadata storage (Requirements 1.3, 3.1)

**Key Settings**:
```bash
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=title_chain
POSTGRES_USER=postgres
POSTGRES_PASSWORD=<strong-password>
```

**Resource Allocation**:
```yaml
deploy:
  resources:
    limits:
      cpus: '2.0'
      memory: 2G
```

**Performance Tuning**:
```sql
-- Connection pooling
max_connections = 100
shared_buffers = 512MB
effective_cache_size = 1GB
work_mem = 16MB
maintenance_work_mem = 128MB

-- Query optimization
random_page_cost = 1.1  # For SSD
effective_io_concurrency = 200
```

### Neo4j Configuration

**Purpose**: Configure graph database (Requirements 4.1-4.4)

**Key Settings**:
```bash
NEO4J_URI=bolt://neo4j:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=<strong-password>
NEO4J_DATABASE=neo4j
```

**Resource Allocation**:
```yaml
deploy:
  resources:
    limits:
      cpus: '2.0'
      memory: 4G
```

**Performance Tuning**:
```bash
# Memory settings
NEO4J_dbms_memory_heap_initial__size=512m
NEO4J_dbms_memory_heap_max__size=2G
NEO4J_dbms_memory_pagecache_size=1G

# Query optimization
NEO4J_dbms_query_cache_size=1000
```

### MinIO Configuration

**Purpose**: Configure document storage (Requirement 1.3)

**Key Settings**:
```bash
MINIO_ENDPOINT=minio:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=<strong-secret>
MINIO_BUCKET=title-documents
MINIO_SECURE=false  # true for HTTPS
```

**Resource Allocation**:
```yaml
deploy:
  resources:
    limits:
      cpus: '1.0'
      memory: 2G
```

**Advanced Configuration**:
```bash
# Lifecycle policies
MINIO_LIFECYCLE_DAYS=365  # Archive after 1 year

# Versioning
MINIO_VERSIONING=true

# Encryption
MINIO_ENCRYPTION=true
```

## Performance Tuning

### Meeting Performance Requirements

**Requirement 10.1**: Small files (<50 docs) in <10 minutes
**Requirement 10.2**: Large files (50-200 docs) in <30 minutes

### Configuration for Performance

```bash
# Increase parallel processing
MAX_WORKERS=8

# Adjust timeouts
SMALL_FILE_TIMEOUT=600   # 10 minutes
LARGE_FILE_TIMEOUT=1800  # 30 minutes

# Enable parallel document processing
ENABLE_PARALLEL_PROCESSING=true
```

### Scaling Strategy

**Horizontal Scaling** (Recommended):
```bash
# Docker Compose
docker-compose up -d --scale ocr-agent=4 --scale nlp-agent=3

# Kubernetes
kubectl scale deployment title-chain-ocr-agent --replicas=4 -n title-chain
kubectl scale deployment title-chain-nlp-agent --replicas=3 -n title-chain
```

**Vertical Scaling**:
```yaml
# Increase resources per instance
resources:
  limits:
    cpus: '4.0'
    memory: 8G
```

### Database Optimization

**PostgreSQL**:
```sql
-- Create indexes
CREATE INDEX idx_documents_property_id ON documents(property_id);
CREATE INDEX idx_documents_status ON documents(processing_status);
CREATE INDEX idx_entities_document_id ON entities(document_id);
CREATE INDEX idx_entities_type ON entities(entity_type);

-- Analyze tables
ANALYZE documents;
ANALYZE entities;
ANALYZE relationships;
```

**Neo4j**:
```cypher
// Create indexes
CREATE INDEX property_id_index FOR (p:Property) ON (p.property_id);
CREATE INDEX entity_name_index FOR (e:Entity) ON (e.name);
CREATE INDEX transaction_date_index FOR (t:Transaction) ON (t.date);

// Create constraints
CREATE CONSTRAINT property_id_unique FOR (p:Property) REQUIRE p.property_id IS UNIQUE;
```

### Monitoring Performance

```bash
# Check processing times
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT 
    CASE 
      WHEN document_count < 50 THEN 'small'
      WHEN document_count BETWEEN 50 AND 200 THEN 'large'
    END as file_size,
    AVG(processing_time_seconds) as avg_time,
    MAX(processing_time_seconds) as max_time
  FROM processing_metrics
  WHERE created_at > NOW() - INTERVAL '24 hours'
  GROUP BY file_size;"
```

## Security Hardening

### Password Security

```bash
# Generate strong passwords
openssl rand -base64 32

# Update all services
RABBITMQ_PASSWORD=$(openssl rand -base64 32)
POSTGRES_PASSWORD=$(openssl rand -base64 32)
NEO4J_PASSWORD=$(openssl rand -base64 32)
MINIO_SECRET_KEY=$(openssl rand -base64 32)
SECRET_KEY=$(openssl rand -base64 32)
```

### Network Security

**Docker Compose**:
```yaml
networks:
  title-chain-network:
    driver: bridge
    internal: true  # Isolate from external networks
```

**Kubernetes Network Policies**:
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: api-network-policy
spec:
  podSelector:
    matchLabels:
      app: title-chain-api
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: ingress-nginx
```

### SSL/TLS Configuration

**MinIO with SSL**:
```bash
MINIO_SECURE=true
MINIO_ENDPOINT=minio.yourdomain.com:9000
```

**API with SSL** (via reverse proxy):
```nginx
server {
    listen 443 ssl http2;
    server_name api.yourdomain.com;
    
    ssl_certificate /etc/ssl/certs/api.crt;
    ssl_certificate_key /etc/ssl/private/api.key;
    
    location / {
        proxy_pass http://localhost:8000;
    }
}
```

### Access Control

```bash
# Enable authentication
ENABLE_AUTH=true

# Configure JWT
SECRET_KEY=<strong-random-key>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Rate limiting
RATE_LIMIT_ENABLED=true
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_PERIOD=60  # seconds
```

## High Availability Configuration

### Multi-Instance Deployment

**Docker Compose**:
```yaml
services:
  api:
    deploy:
      replicas: 3
      update_config:
        parallelism: 1
        delay: 10s
      restart_policy:
        condition: on-failure
        max_attempts: 3
```

**Kubernetes**:
```yaml
spec:
  replicas: 5
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
```

### Load Balancing

**NGINX Configuration**:
```nginx
upstream api_backend {
    least_conn;
    server api-1:8000;
    server api-2:8000;
    server api-3:8000;
}

server {
    listen 80;
    location / {
        proxy_pass http://api_backend;
    }
}
```

### Database Replication

**PostgreSQL Replication**:
```yaml
# Primary
postgres-primary:
  image: postgres:16
  environment:
    POSTGRES_REPLICATION_MODE: master

# Replica
postgres-replica:
  image: postgres:16
  environment:
    POSTGRES_REPLICATION_MODE: slave
    POSTGRES_MASTER_HOST: postgres-primary
```

### Health Checks

```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 40s
```

## Monitoring and Observability

### Logging Configuration

```bash
# Log levels by environment
LOG_LEVEL=DEBUG    # Development
LOG_LEVEL=INFO     # Staging
LOG_LEVEL=WARNING  # Production

# Structured logging
LOG_FORMAT=json
LOG_OUTPUT=stdout

# Log rotation
LOG_MAX_SIZE=100M
LOG_MAX_FILES=10
```

### Metrics Collection

```bash
# Enable metrics
ENABLE_METRICS=true
METRICS_PORT=9090

# Prometheus endpoint
METRICS_ENDPOINT=/metrics
```

### Distributed Tracing

```bash
# Enable tracing
ENABLE_TRACING=true

# Jaeger configuration
JAEGER_AGENT_HOST=jaeger
JAEGER_AGENT_PORT=6831
JAEGER_SAMPLER_TYPE=probabilistic
JAEGER_SAMPLER_PARAM=0.1  # 10% sampling
```

### Health Monitoring

```bash
# Health check endpoints
/health          # Overall health
/health/ready    # Readiness probe
/health/live     # Liveness probe

# Check health
curl http://localhost:8000/health
```

## Configuration Validation

### Pre-Deployment Checklist

```bash
# Validate environment file
python scripts/validate_env.py

# Test database connections
python scripts/test_connections.py

# Verify resource limits
docker-compose config

# Check for security issues
docker-compose config | grep -i "password\|secret"
```

### Configuration Testing

```bash
# Test configuration
docker-compose -f docker-compose.prod.yml config

# Dry run deployment
docker-compose -f docker-compose.prod.yml up --no-start

# Kubernetes validation
kubectl apply --dry-run=client -f k8s/
```

## Troubleshooting Configuration Issues

### Common Problems

**Issue**: Service won't start
```bash
# Check configuration
docker-compose config
docker-compose logs service-name

# Verify environment variables
docker exec service-name env
```

**Issue**: Connection failures
```bash
# Test connectivity
docker exec api ping postgres
docker exec api nc -zv rabbitmq 5672

# Check network
docker network inspect title-chain-network
```

**Issue**: Performance problems
```bash
# Check resource usage
docker stats

# Review configuration
docker inspect service-name | grep -A 10 Resources
```

## References

- [ENVIRONMENT_VARIABLES.md](ENVIRONMENT_VARIABLES.md) - Complete variable reference
- [DEPLOYMENT.md](DEPLOYMENT.md) - Deployment procedures
- [OPERATIONS.md](OPERATIONS.md) - Operational procedures
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Troubleshooting guide

---

**Document Version**: 1.0.0  
**Last Updated**: 2024  
**Maintained By**: Title Chain Development Team
