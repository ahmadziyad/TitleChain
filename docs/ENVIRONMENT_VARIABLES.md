# Environment Variables Reference

This document provides a comprehensive reference for all environment variables used in the Title Chain Automation System.

## Table of Contents

- [Overview](#overview)
- [Application Configuration](#application-configuration)
- [API Configuration](#api-configuration)
- [Message Queue Configuration](#message-queue-configuration)
- [Database Configuration](#database-configuration)
- [Storage Configuration](#storage-configuration)
- [OCR Configuration](#ocr-configuration)
- [NLP Configuration](#nlp-configuration)
- [Processing Configuration](#processing-configuration)
- [Security Configuration](#security-configuration)
- [Monitoring Configuration](#monitoring-configuration)
- [Environment-Specific Settings](#environment-specific-settings)

## Overview

Environment variables are used to configure the Title Chain Automation System across different deployment environments (development, staging, production). This approach allows for:

- Separation of configuration from code
- Easy deployment across different environments
- Secure handling of sensitive credentials
- Runtime configuration without code changes

### Configuration Files

- **Development**: `.env` or `.env.example`
- **Production**: `.env.production`
- **Docker Compose**: Loaded via `env_file` directive
- **Kubernetes**: Configured via ConfigMaps and Secrets

### Security Best Practices

1. **Never commit** `.env` or `.env.production` files to version control
2. Use strong, unique passwords for all services
3. Rotate credentials regularly
4. Use secret management systems in production (Vault, AWS Secrets Manager)
5. Limit access to environment files

## Application Configuration

### APP_NAME

- **Description**: Application name used in logging and monitoring
- **Type**: String
- **Default**: `Title Chain Automation System`
- **Required**: Yes
- **Example**: `APP_NAME=Title Chain Automation System`

### APP_VERSION

- **Description**: Application version for tracking deployments
- **Type**: String (Semantic Versioning)
- **Default**: `1.0.0`
- **Required**: Yes
- **Example**: `APP_VERSION=1.2.3`

### ENVIRONMENT

- **Description**: Deployment environment identifier
- **Type**: String (enum)
- **Valid Values**: `development`, `staging`, `production`
- **Default**: `development`
- **Required**: Yes
- **Example**: `ENVIRONMENT=production`
- **Impact**: 
  - Controls logging verbosity
  - Enables/disables debug features
  - Affects error reporting behavior

### DEBUG

- **Description**: Enable debug mode with verbose logging
- **Type**: Boolean
- **Valid Values**: `true`, `false`
- **Default**: `true` (development), `false` (production)
- **Required**: Yes
- **Example**: `DEBUG=false`
- **Warning**: Never enable in production (performance impact, security risk)

### LOG_LEVEL

- **Description**: Logging level for application logs
- **Type**: String (enum)
- **Valid Values**: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`
- **Default**: `INFO`
- **Required**: Yes
- **Example**: `LOG_LEVEL=INFO`
- **Recommendations**:
  - Development: `DEBUG`
  - Staging: `INFO`
  - Production: `WARNING` or `INFO`

## API Configuration

### API_HOST

- **Description**: Host address for API server to bind to
- **Type**: String (IP address)
- **Default**: `0.0.0.0`
- **Required**: Yes
- **Example**: `API_HOST=0.0.0.0`
- **Notes**: 
  - `0.0.0.0` binds to all interfaces
  - `127.0.0.1` binds to localhost only

### API_PORT

- **Description**: Port number for API server
- **Type**: Integer
- **Default**: `8000`
- **Required**: Yes
- **Example**: `API_PORT=8000`
- **Valid Range**: 1024-65535 (avoid privileged ports <1024)

### API_PREFIX

- **Description**: URL prefix for all API routes
- **Type**: String
- **Default**: `/api`
- **Required**: Yes
- **Example**: `API_PREFIX=/api/v1`
- **Notes**: Must start with `/`, no trailing slash

## Message Queue Configuration

### RABBITMQ_HOST

- **Description**: RabbitMQ server hostname or IP address
- **Type**: String
- **Default**: `localhost` (development), `rabbitmq` (Docker)
- **Required**: Yes
- **Example**: `RABBITMQ_HOST=rabbitmq`

### RABBITMQ_PORT

- **Description**: RabbitMQ AMQP port
- **Type**: Integer
- **Default**: `5672`
- **Required**: Yes
- **Example**: `RABBITMQ_PORT=5672`

### RABBITMQ_USER

- **Description**: RabbitMQ authentication username
- **Type**: String
- **Default**: `admin`
- **Required**: Yes
- **Example**: `RABBITMQ_USER=admin`
- **Security**: Change default in production

### RABBITMQ_PASSWORD

- **Description**: RabbitMQ authentication password
- **Type**: String (sensitive)
- **Default**: None
- **Required**: Yes
- **Example**: `RABBITMQ_PASSWORD=strong_password_here`
- **Security**: 
  - Use strong passwords (16+ characters)
  - Never use default passwords in production
  - Rotate regularly

### RABBITMQ_VHOST

- **Description**: RabbitMQ virtual host for isolation
- **Type**: String
- **Default**: `/`
- **Required**: Yes
- **Example**: `RABBITMQ_VHOST=/title_chain`

### RABBITMQ_EXCHANGE

- **Description**: Exchange name for message routing
- **Type**: String
- **Default**: `title_chain_exchange`
- **Required**: Yes
- **Example**: `RABBITMQ_EXCHANGE=title_chain_exchange`

### RABBITMQ_QUEUE_PREFIX

- **Description**: Prefix for queue names
- **Type**: String
- **Default**: `title_chain`
- **Required**: Yes
- **Example**: `RABBITMQ_QUEUE_PREFIX=title_chain`

## Database Configuration

### PostgreSQL Configuration

#### POSTGRES_HOST

- **Description**: PostgreSQL server hostname or IP
- **Type**: String
- **Default**: `localhost` (development), `postgres` (Docker)
- **Required**: Yes
- **Example**: `POSTGRES_HOST=postgres`

#### POSTGRES_PORT

- **Description**: PostgreSQL server port
- **Type**: Integer
- **Default**: `5432`
- **Required**: Yes
- **Example**: `POSTGRES_PORT=5432`

#### POSTGRES_DB

- **Description**: PostgreSQL database name
- **Type**: String
- **Default**: `title_chain`
- **Required**: Yes
- **Example**: `POSTGRES_DB=title_chain`

#### POSTGRES_USER

- **Description**: PostgreSQL authentication username
- **Type**: String
- **Default**: `postgres`
- **Required**: Yes
- **Example**: `POSTGRES_USER=postgres`

#### POSTGRES_PASSWORD

- **Description**: PostgreSQL authentication password
- **Type**: String (sensitive)
- **Default**: None
- **Required**: Yes
- **Example**: `POSTGRES_PASSWORD=strong_password_here`
- **Security**: Use strong passwords, rotate regularly

#### DATABASE_URL

- **Description**: Complete PostgreSQL connection string
- **Type**: String (connection URI)
- **Default**: None
- **Required**: Yes
- **Format**: `postgresql://[user]:[password]@[host]:[port]/[database]`
- **Example**: `DATABASE_URL=postgresql://postgres:password@postgres:5432/title_chain`
- **Notes**: Must match individual PostgreSQL settings

### Neo4j Configuration

#### NEO4J_URI

- **Description**: Neo4j connection URI
- **Type**: String (URI)
- **Default**: `bolt://localhost:7687` (development), `bolt://neo4j:7687` (Docker)
- **Required**: Yes
- **Example**: `NEO4J_URI=bolt://neo4j:7687`
- **Protocols**: `bolt://`, `neo4j://`, `bolt+s://`, `neo4j+s://`

#### NEO4J_USER

- **Description**: Neo4j authentication username
- **Type**: String
- **Default**: `neo4j`
- **Required**: Yes
- **Example**: `NEO4J_USER=neo4j`

#### NEO4J_PASSWORD

- **Description**: Neo4j authentication password
- **Type**: String (sensitive)
- **Default**: None
- **Required**: Yes
- **Example**: `NEO4J_PASSWORD=strong_password_here`
- **Security**: Change default password immediately

#### NEO4J_DATABASE

- **Description**: Neo4j database name
- **Type**: String
- **Default**: `neo4j`
- **Required**: Yes
- **Example**: `NEO4J_DATABASE=neo4j`

## Storage Configuration

### MINIO_ENDPOINT

- **Description**: MinIO/S3 server endpoint
- **Type**: String (host:port)
- **Default**: `localhost:9000` (development), `minio:9000` (Docker)
- **Required**: Yes
- **Example**: `MINIO_ENDPOINT=minio:9000`
- **Notes**: Do not include protocol (http/https)

### MINIO_ACCESS_KEY

- **Description**: MinIO/S3 access key ID
- **Type**: String
- **Default**: `minioadmin`
- **Required**: Yes
- **Example**: `MINIO_ACCESS_KEY=minioadmin`
- **Security**: Change default in production

### MINIO_SECRET_KEY

- **Description**: MinIO/S3 secret access key
- **Type**: String (sensitive)
- **Default**: None
- **Required**: Yes
- **Example**: `MINIO_SECRET_KEY=strong_secret_key_here`
- **Security**: Use strong keys (20+ characters)

### MINIO_BUCKET

- **Description**: S3 bucket name for document storage
- **Type**: String
- **Default**: `title-documents`
- **Required**: Yes
- **Example**: `MINIO_BUCKET=title-documents`
- **Notes**: Bucket is created automatically if it doesn't exist

### MINIO_SECURE

- **Description**: Use HTTPS for MinIO connections
- **Type**: Boolean
- **Valid Values**: `true`, `false`
- **Default**: `false`
- **Required**: Yes
- **Example**: `MINIO_SECURE=true`
- **Recommendation**: Set to `true` in production with SSL certificates

## OCR Configuration

### TESSERACT_PATH

- **Description**: Path to Tesseract OCR executable
- **Type**: String (file path)
- **Default**: `/usr/bin/tesseract`
- **Required**: Yes
- **Example**: `TESSERACT_PATH=/usr/bin/tesseract`
- **Notes**: Must point to valid Tesseract installation

### OCR_CONFIDENCE_THRESHOLD

- **Description**: Minimum confidence score for OCR results (Requirement 1.1)
- **Type**: Float
- **Valid Range**: 0.0 - 1.0
- **Default**: `0.95`
- **Required**: Yes
- **Example**: `OCR_CONFIDENCE_THRESHOLD=0.95`
- **Notes**: 
  - 0.95 = 95% confidence requirement
  - Lower values accept more uncertain results
  - Higher values may reject valid text

### OCR_LANGUAGE

- **Description**: Tesseract language model to use
- **Type**: String (language code)
- **Default**: `eng`
- **Required**: Yes
- **Example**: `OCR_LANGUAGE=eng`
- **Valid Values**: `eng`, `spa`, `fra`, `deu`, etc.
- **Notes**: Language data must be installed

## NLP Configuration

### SPACY_MODEL

- **Description**: spaCy NLP model to load
- **Type**: String (model name)
- **Default**: `en_core_web_lg`
- **Required**: Yes
- **Example**: `SPACY_MODEL=en_core_web_lg`
- **Valid Values**:
  - `en_core_web_sm`: Small model (faster, less accurate)
  - `en_core_web_md`: Medium model (balanced)
  - `en_core_web_lg`: Large model (slower, more accurate)
- **Notes**: Model must be installed via `python -m spacy download`

### NLP_CONFIDENCE_THRESHOLD

- **Description**: Minimum confidence score for entity extraction (Requirement 3.5)
- **Type**: Float
- **Valid Range**: 0.0 - 1.0
- **Default**: `0.80`
- **Required**: Yes
- **Example**: `NLP_CONFIDENCE_THRESHOLD=0.80`
- **Notes**: Lower values extract more entities with lower confidence

## Processing Configuration

### MAX_WORKERS

- **Description**: Number of parallel processing workers (Requirement 10.3)
- **Type**: Integer
- **Default**: `4`
- **Required**: Yes
- **Example**: `MAX_WORKERS=8`
- **Recommendations**:
  - Set to number of CPU cores
  - Reduce if memory constrained
  - Increase for higher throughput

### PROCESSING_TIMEOUT

- **Description**: Timeout for individual document processing (seconds)
- **Type**: Integer
- **Default**: `300` (5 minutes)
- **Required**: Yes
- **Example**: `PROCESSING_TIMEOUT=600`

### MAX_RETRIES

- **Description**: Maximum retry attempts for failed operations (Requirement 2.5)
- **Type**: Integer
- **Default**: `3`
- **Required**: Yes
- **Example**: `MAX_RETRIES=3`

### RETRY_DELAY

- **Description**: Initial delay between retries (seconds)
- **Type**: Integer
- **Default**: `2`
- **Required**: Yes
- **Example**: `RETRY_DELAY=2`
- **Notes**: Uses exponential backoff (2s, 4s, 8s)

### Performance Thresholds

#### SMALL_FILE_THRESHOLD

- **Description**: Document count threshold for small files (Requirement 10.1)
- **Type**: Integer
- **Default**: `50`
- **Required**: Yes
- **Example**: `SMALL_FILE_THRESHOLD=50`

#### SMALL_FILE_TIMEOUT

- **Description**: Processing timeout for small files in seconds (Requirement 10.1)
- **Type**: Integer
- **Default**: `600` (10 minutes)
- **Required**: Yes
- **Example**: `SMALL_FILE_TIMEOUT=600`
- **Target**: <10 minutes for <50 documents

#### LARGE_FILE_THRESHOLD

- **Description**: Document count threshold for large files (Requirement 10.2)
- **Type**: Integer
- **Default**: `200`
- **Required**: Yes
- **Example**: `LARGE_FILE_THRESHOLD=200`

#### LARGE_FILE_TIMEOUT

- **Description**: Processing timeout for large files in seconds (Requirement 10.2)
- **Type**: Integer
- **Default**: `1800` (30 minutes)
- **Required**: Yes
- **Example**: `LARGE_FILE_TIMEOUT=1800`
- **Target**: <30 minutes for 50-200 documents

## Security Configuration

### SECRET_KEY

- **Description**: Secret key for JWT token signing and encryption
- **Type**: String (sensitive)
- **Default**: None
- **Required**: Yes
- **Example**: `SECRET_KEY=your-secret-key-here`
- **Security**:
  - Use cryptographically random string
  - Minimum 32 characters
  - Generate with: `openssl rand -base64 32`
  - Never commit to version control
  - Rotate periodically

### ALGORITHM

- **Description**: Algorithm for JWT token signing
- **Type**: String
- **Default**: `HS256`
- **Required**: Yes
- **Example**: `ALGORITHM=HS256`
- **Valid Values**: `HS256`, `HS384`, `HS512`, `RS256`, `RS384`, `RS512`

### ACCESS_TOKEN_EXPIRE_MINUTES

- **Description**: JWT token expiration time in minutes
- **Type**: Integer
- **Default**: `30`
- **Required**: Yes
- **Example**: `ACCESS_TOKEN_EXPIRE_MINUTES=60`
- **Recommendations**:
  - Shorter for higher security
  - Longer for better user experience
  - Balance based on requirements

## Monitoring Configuration

### ENABLE_TRACING

- **Description**: Enable distributed tracing
- **Type**: Boolean
- **Valid Values**: `true`, `false`
- **Default**: `true`
- **Required**: Yes
- **Example**: `ENABLE_TRACING=true`
- **Notes**: Helps debug issues across services

### ENABLE_METRICS

- **Description**: Enable metrics collection
- **Type**: Boolean
- **Valid Values**: `true`, `false`
- **Default**: `true`
- **Required**: Yes
- **Example**: `ENABLE_METRICS=true`
- **Notes**: Required for performance monitoring

## Environment-Specific Settings

### Development Environment

```bash
# Minimal security, verbose logging
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG
RABBITMQ_PASSWORD=admin123
POSTGRES_PASSWORD=postgres123
NEO4J_PASSWORD=neo4j123
MINIO_SECRET_KEY=minioadmin123
SECRET_KEY=dev-secret-key-not-for-production
```

### Staging Environment

```bash
# Production-like, with debugging enabled
ENVIRONMENT=staging
DEBUG=false
LOG_LEVEL=INFO
RABBITMQ_PASSWORD=staging_strong_password
POSTGRES_PASSWORD=staging_strong_password
NEO4J_PASSWORD=staging_strong_password
MINIO_SECRET_KEY=staging_strong_secret
SECRET_KEY=staging_secret_key_32_chars_min
```

### Production Environment

```bash
# Maximum security, minimal logging
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=WARNING
RABBITMQ_PASSWORD=prod_very_strong_password_here
POSTGRES_PASSWORD=prod_very_strong_password_here
NEO4J_PASSWORD=prod_very_strong_password_here
MINIO_SECRET_KEY=prod_very_strong_secret_here
SECRET_KEY=prod_secret_key_min_32_chars_random
MINIO_SECURE=true
```

## Validation and Testing

### Validate Configuration

```bash
# Check all required variables are set
python scripts/validate_env.py

# Test database connections
python scripts/test_connections.py
```

### Generate Strong Passwords

```bash
# Generate random password
openssl rand -base64 32

# Generate multiple passwords
for i in {1..5}; do openssl rand -base64 32; done
```

### Environment File Template

Create from example:
```bash
# Development
cp .env.example .env

# Production
cp .env.production.example .env.production
```

## Troubleshooting

### Common Issues

#### Missing Environment Variables

**Error**: `KeyError: 'VARIABLE_NAME'`

**Solution**: Ensure all required variables are set in environment file

#### Invalid Values

**Error**: `ValueError: invalid literal for int()`

**Solution**: Check variable types match expected format

#### Connection Failures

**Error**: `Connection refused` or `Authentication failed`

**Solution**: Verify service hostnames and credentials

### Debugging

```bash
# Print all environment variables
docker exec title-chain-api env

# Check specific variable
docker exec title-chain-api printenv POSTGRES_HOST

# Kubernetes
kubectl exec -n title-chain <pod-name> -- env
```

## Security Checklist

Before deploying to production:

- [ ] All default passwords changed
- [ ] Strong passwords used (16+ characters)
- [ ] SECRET_KEY is cryptographically random
- [ ] DEBUG set to false
- [ ] LOG_LEVEL set to WARNING or INFO
- [ ] MINIO_SECURE set to true (if using SSL)
- [ ] Environment files not committed to git
- [ ] Secrets stored in secure vault
- [ ] Access to environment files restricted
- [ ] Credentials rotation schedule established

## References

- [DEPLOYMENT.md](DEPLOYMENT.md) - Deployment procedures
- [OPERATIONS.md](OPERATIONS.md) - Operational procedures
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Troubleshooting guide
- [Requirements Document](../.kiro/specs/title-chain-automation/requirements.md)

---

**Document Version**: 1.0.0  
**Last Updated**: 2024  
**Maintained By**: Title Chain Development Team
