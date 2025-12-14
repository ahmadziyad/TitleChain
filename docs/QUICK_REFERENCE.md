# Quick Reference Guide

Quick commands and procedures for common operations.

## Service Management

### Docker Compose

```bash
# Start all services
docker-compose -f docker-compose.prod.yml up -d

# Stop all services
docker-compose -f docker-compose.prod.yml down

# Restart a service
docker-compose -f docker-compose.prod.yml restart api

# View logs
docker-compose -f docker-compose.prod.yml logs -f api

# Check status
docker-compose -f docker-compose.prod.yml ps

# Scale services
docker-compose -f docker-compose.prod.yml up -d --scale ocr-agent=4
```

### Kubernetes

```bash
# Get all resources
kubectl get all -n title-chain

# Check pod status
kubectl get pods -n title-chain

# View logs
kubectl logs -n title-chain -l app=title-chain-api --tail=100 -f

# Restart deployment
kubectl rollout restart deployment/title-chain-api -n title-chain

# Scale deployment
kubectl scale deployment title-chain-ocr-agent -n title-chain --replicas=4

# Port forward for testing
kubectl port-forward -n title-chain svc/title-chain-api-service 8000:8000
```

## Health Checks

```bash
# API health
curl http://localhost:8000/health

# RabbitMQ
docker exec title-chain-rabbitmq-prod rabbitmq-diagnostics -q ping

# PostgreSQL
docker exec title-chain-postgres-prod pg_isready -U postgres

# Neo4j
docker exec title-chain-neo4j-prod cypher-shell -u neo4j -p password "RETURN 1"

# MinIO
curl http://localhost:9000/minio/health/live
```

## Database Operations

### PostgreSQL

```bash
# Connect to database
docker exec -it title-chain-postgres-prod psql -U postgres -d title_chain

# Run query
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c "SELECT COUNT(*) FROM documents;"

# Backup
docker exec title-chain-postgres-prod pg_dump -U postgres title_chain > backup.sql

# Restore
cat backup.sql | docker exec -i title-chain-postgres-prod psql -U postgres -d title_chain

# Vacuum
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c "VACUUM ANALYZE;"
```

### Neo4j

```bash
# Connect to Neo4j
docker exec -it title-chain-neo4j-prod cypher-shell -u neo4j -p password

# Run query
docker exec title-chain-neo4j-prod cypher-shell -u neo4j -p password "MATCH (n) RETURN count(n)"

# Backup
docker exec title-chain-neo4j-prod neo4j-admin database dump neo4j --to-path=/backups

# Check status
docker exec title-chain-neo4j-prod cypher-shell -u neo4j -p password "CALL dbms.components()"
```

## Message Queue

```bash
# List queues
docker exec title-chain-rabbitmq-prod rabbitmqctl list_queues name messages consumers

# List exchanges
docker exec title-chain-rabbitmq-prod rabbitmqctl list_exchanges

# Purge queue (careful!)
docker exec title-chain-rabbitmq-prod rabbitmqctl purge_queue queue_name

# Check connections
docker exec title-chain-rabbitmq-prod rabbitmqctl list_connections
```

## Monitoring

```bash
# Resource usage
docker stats

# Disk usage
df -h
docker system df

# Check processing status
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT processing_status, COUNT(*) FROM documents GROUP BY processing_status;"

# Check queue depth
docker exec title-chain-rabbitmq-prod rabbitmqctl list_queues name messages
```

## Troubleshooting

```bash
# View recent errors
docker-compose logs --since 1h | grep -i error

# Check container health
docker inspect title-chain-api | grep -A 10 Health

# Test connectivity
docker exec title-chain-api ping postgres
docker exec title-chain-api nc -zv rabbitmq 5672

# Check environment variables
docker exec title-chain-api env | grep POSTGRES
```

## Backup & Restore

```bash
# Quick backup all
docker exec title-chain-postgres-prod pg_dump -U postgres title_chain > postgres_backup.sql
docker exec title-chain-neo4j-prod neo4j-admin database dump neo4j --to-path=/backups

# Quick restore PostgreSQL
cat postgres_backup.sql | docker exec -i title-chain-postgres-prod psql -U postgres -d title_chain
```

## Performance

```bash
# Check processing times
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT AVG(processing_time_seconds), MAX(processing_time_seconds) FROM processing_metrics WHERE created_at > NOW() - INTERVAL '1 hour';"

# Find slow queries
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT query, mean_time FROM pg_stat_statements ORDER BY mean_time DESC LIMIT 5;"
```

## Common Issues

### Service won't start
```bash
docker-compose logs service-name
docker inspect service-name
```

### High memory usage
```bash
docker stats
docker-compose restart service-name
```

### Queue backed up
```bash
docker-compose up -d --scale ocr-agent=4
```

### Database connection errors
```bash
docker-compose restart postgres
docker exec title-chain-postgres-prod psql -U postgres -c "SELECT count(*) FROM pg_stat_activity;"
```

## API Endpoints

```bash
# Health check
GET http://localhost:8000/health

# Upload document
POST http://localhost:8000/api/properties/{propertyId}/documents

# Get title chain
GET http://localhost:8000/api/properties/{propertyId}/title-chain

# Get alerts
GET http://localhost:8000/api/properties/{propertyId}/alerts

# API documentation
http://localhost:8000/docs
```

## Environment Variables

Key variables to check:

```bash
# Database
DATABASE_URL
POSTGRES_HOST
POSTGRES_PASSWORD

# Message Queue
RABBITMQ_HOST
RABBITMQ_PASSWORD

# Storage
MINIO_ENDPOINT
MINIO_SECRET_KEY

# Performance
MAX_WORKERS
SMALL_FILE_TIMEOUT
LARGE_FILE_TIMEOUT
```

## Emergency Procedures

### Complete restart
```bash
docker-compose -f docker-compose.prod.yml down
docker-compose -f docker-compose.prod.yml up -d
```

### Rollback (Kubernetes)
```bash
kubectl rollout undo deployment/title-chain-api -n title-chain
```

### Clear stuck queue
```bash
docker exec title-chain-rabbitmq-prod rabbitmqctl purge_queue title_chain_ocr
docker-compose restart ocr-agent
```

---

For detailed information, see:
- [DEPLOYMENT.md](DEPLOYMENT.md) - Full deployment guide
- [OPERATIONS.md](OPERATIONS.md) - Operations procedures
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Detailed troubleshooting
