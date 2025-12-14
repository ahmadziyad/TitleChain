# Troubleshooting Guide

This guide provides detailed troubleshooting steps for common issues in the Title Chain Automation System.

## Table of Contents

- [Quick Diagnostics](#quick-diagnostics)
- [Service-Specific Issues](#service-specific-issues)
- [Performance Issues](#performance-issues)
- [Data Issues](#data-issues)
- [Network and Connectivity](#network-and-connectivity)
- [Debugging Tools](#debugging-tools)

## Quick Diagnostics

### Health Check Commands

```bash
# Docker Compose
docker-compose -f docker-compose.prod.yml ps
docker-compose -f docker-compose.prod.yml logs --tail=50

# Kubernetes
kubectl get pods -n title-chain
kubectl get svc -n title-chain
kubectl logs -n title-chain -l app=title-chain-api --tail=50
```

### System Status Check

```bash
# Check API health
curl http://localhost:8000/health

# Check RabbitMQ
curl -u admin:password http://localhost:15672/api/overview

# Check PostgreSQL
docker exec title-chain-postgres-prod pg_isready -U postgres

# Check Neo4j
docker exec title-chain-neo4j-prod cypher-shell -u neo4j -p password "RETURN 1"

# Check MinIO
curl http://localhost:9000/minio/health/live
```

## Service-Specific Issues

### API Service Issues

#### Issue: API Returns 500 Internal Server Error

**Symptoms**:
- API requests fail with 500 status code
- Error messages in API logs

**Diagnosis**:
```bash
# Check API logs
docker-compose logs api --tail=100

# Check database connectivity
docker exec title-chain-api python -c "from src.infrastructure.database import get_db; next(get_db())"
```

**Solutions**:
1. Check database connection settings
2. Verify all required environment variables are set
3. Check for application errors in logs
4. Restart API service: `docker-compose restart api`

#### Issue: API Slow Response Times

**Symptoms**:
- Requests take longer than expected
- Timeout errors

**Diagnosis**:
```bash
# Check resource usage
docker stats title-chain-api

# Check database query performance
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c "SELECT * FROM pg_stat_activity;"
```

**Solutions**:
1. Increase API service resources
2. Optimize database queries
3. Add database indexes
4. Scale API horizontally
5. Implement caching

### OCR Agent Issues

#### Issue: OCR Agent Not Processing Documents

**Symptoms**:
- Documents stuck in "uploaded" status
- No OCR results in database
- OCR agent logs show no activity

**Diagnosis**:
```bash
# Check OCR agent status
docker-compose logs ocr-agent --tail=100

# Check RabbitMQ queue
docker exec title-chain-rabbitmq-prod rabbitmqctl list_queues name messages

# Verify Tesseract installation
docker exec title-chain-ocr-agent tesseract --version
```

**Solutions**:
1. Restart OCR agent: `docker-compose restart ocr-agent`
2. Check RabbitMQ connection
3. Verify message queue configuration
4. Check for memory issues
5. Verify Tesseract is properly installed

#### Issue: Low OCR Accuracy

**Symptoms**:
- OCR confidence scores below 95% threshold
- Incorrect text extraction
- Missing text from documents

**Diagnosis**:
```bash
# Check OCR confidence scores in database
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT document_id, confidence FROM ocr_results WHERE confidence < 0.95;"

# Review sample OCR output
docker-compose logs ocr-agent | grep "confidence"
```

**Solutions**:
1. Improve document image quality
2. Adjust OCR preprocessing parameters
3. Use specialized OCR models for handwritten text
4. Lower confidence threshold if acceptable
5. Manual review for low-confidence results

#### Issue: OCR Agent High Memory Usage

**Symptoms**:
- OCR agent container being killed
- Out of memory errors in logs

**Diagnosis**:
```bash
# Monitor memory usage
docker stats title-chain-ocr-agent

# Check for memory leaks
docker exec title-chain-ocr-agent ps aux
```

**Solutions**:
1. Increase memory limits in docker-compose.prod.yml
2. Reduce MAX_WORKERS setting
3. Process documents in smaller batches
4. Implement memory cleanup after processing
5. Check for memory leaks in code

### Legal NLP Agent Issues

#### Issue: Entity Extraction Failures

**Symptoms**:
- No entities extracted from documents
- Low confidence scores
- Missing relationships

**Diagnosis**:
```bash
# Check NLP agent logs
docker-compose logs nlp-agent --tail=100

# Verify spaCy model
docker exec title-chain-nlp-agent python -c "import spacy; nlp = spacy.load('en_core_web_lg'); print('Model loaded')"

# Check extracted entities
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT document_id, COUNT(*) FROM entities GROUP BY document_id;"
```

**Solutions**:
1. Verify spaCy model is installed
2. Check document text quality from OCR
3. Adjust NLP confidence threshold
4. Retrain model with legal document corpus
5. Review entity extraction patterns

#### Issue: NLP Agent Slow Processing

**Symptoms**:
- Long processing times per document
- Queue backlog building up

**Diagnosis**:
```bash
# Check processing times
docker-compose logs nlp-agent | grep "processing_time"

# Monitor CPU usage
docker stats title-chain-nlp-agent
```

**Solutions**:
1. Increase CPU allocation
2. Scale NLP agent horizontally
3. Optimize spaCy pipeline
4. Use smaller spaCy model (en_core_web_sm)
5. Implement batch processing

### RabbitMQ Issues

#### Issue: Messages Not Being Consumed

**Symptoms**:
- Queue depth increasing
- Messages stuck in queue
- Agents not processing

**Diagnosis**:
```bash
# Check queue status
docker exec title-chain-rabbitmq-prod rabbitmqctl list_queues name messages consumers

# Check connections
docker exec title-chain-rabbitmq-prod rabbitmqctl list_connections

# Check RabbitMQ logs
docker-compose logs rabbitmq --tail=100
```

**Solutions**:
1. Restart consumer agents
2. Check agent connection to RabbitMQ
3. Verify queue bindings
4. Check for dead letter queue messages
5. Increase consumer count

#### Issue: RabbitMQ High Memory Usage

**Symptoms**:
- RabbitMQ container using excessive memory
- Performance degradation

**Diagnosis**:
```bash
# Check memory usage
docker exec title-chain-rabbitmq-prod rabbitmqctl status

# Check queue memory
docker exec title-chain-rabbitmq-prod rabbitmqctl list_queues name memory
```

**Solutions**:
1. Increase RabbitMQ memory limits
2. Enable message TTL
3. Implement queue length limits
4. Increase consumer processing rate
5. Purge old messages if safe

### Database Issues

#### Issue: PostgreSQL Connection Pool Exhausted

**Symptoms**:
- "Too many connections" errors
- Connection timeout errors

**Diagnosis**:
```bash
# Check active connections
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT count(*) FROM pg_stat_activity;"

# Check connection limit
docker exec title-chain-postgres-prod psql -U postgres -c \
  "SHOW max_connections;"
```

**Solutions**:
1. Increase max_connections in PostgreSQL
2. Reduce connection pool size in application
3. Implement connection pooling (PgBouncer)
4. Close idle connections
5. Scale database vertically

#### Issue: Slow Database Queries

**Symptoms**:
- Long query execution times
- Database CPU at 100%

**Diagnosis**:
```bash
# Find slow queries
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT query, calls, total_time, mean_time FROM pg_stat_statements ORDER BY mean_time DESC LIMIT 10;"

# Check for missing indexes
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT schemaname, tablename, attname, n_distinct, correlation FROM pg_stats WHERE schemaname = 'public';"
```

**Solutions**:
1. Add indexes for frequently queried columns
2. Optimize query structure
3. Run VACUUM ANALYZE
4. Increase database resources
5. Implement query caching

#### Issue: Neo4j Performance Issues

**Symptoms**:
- Slow graph queries
- High memory usage

**Diagnosis**:
```bash
# Check Neo4j status
docker exec title-chain-neo4j-prod cypher-shell -u neo4j -p password \
  "CALL dbms.queryJmx('org.neo4j:*') YIELD attributes RETURN attributes"

# Check slow queries
docker-compose logs neo4j | grep "WARN"
```

**Solutions**:
1. Create indexes on frequently queried properties
2. Optimize Cypher queries
3. Increase heap size
4. Increase page cache
5. Use query profiling: `PROFILE` or `EXPLAIN`

### Storage Issues

#### Issue: MinIO Connection Failures

**Symptoms**:
- Document upload failures
- "Connection refused" errors

**Diagnosis**:
```bash
# Check MinIO status
curl http://localhost:9000/minio/health/live

# Check MinIO logs
docker-compose logs minio --tail=100

# Test MinIO connectivity
docker exec title-chain-api python -c \
  "from src.services.storage_service import StorageService; s = StorageService(); print('Connected')"
```

**Solutions**:
1. Verify MinIO service is running
2. Check MinIO credentials
3. Verify network connectivity
4. Check firewall rules
5. Restart MinIO service

#### Issue: Disk Space Full

**Symptoms**:
- "No space left on device" errors
- Services failing to start

**Diagnosis**:
```bash
# Check disk usage
df -h

# Check Docker volume usage
docker system df -v

# Check MinIO bucket size
docker exec title-chain-minio-prod du -sh /data
```

**Solutions**:
1. Clean up old logs: `docker system prune`
2. Remove unused volumes: `docker volume prune`
3. Implement log rotation
4. Configure MinIO lifecycle policies
5. Increase disk capacity

## Performance Issues

### Issue: Processing Time Exceeds Requirements

**Requirements**: 
- Small files (<50 docs): <10 minutes (Requirement 10.1)
- Large files (50-200 docs): <30 minutes (Requirement 10.2)

**Symptoms**:
- Processing takes longer than specified
- Timeout errors

**Diagnosis**:
```bash
# Check processing times
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT property_id, document_count, processing_time_seconds FROM processing_metrics ORDER BY processing_time_seconds DESC LIMIT 10;"

# Check agent performance
docker-compose logs | grep "processing_time"

# Monitor resource usage
docker stats
```

**Solutions**:
1. Scale agents horizontally
2. Increase MAX_WORKERS setting
3. Optimize OCR/NLP processing
4. Enable parallel processing
5. Increase resource allocations
6. Profile and optimize bottlenecks

### Issue: High CPU Usage

**Symptoms**:
- CPU at 100% consistently
- System slowdown

**Diagnosis**:
```bash
# Check CPU usage per container
docker stats --no-stream

# Kubernetes
kubectl top pods -n title-chain
```

**Solutions**:
1. Scale services horizontally
2. Increase CPU limits
3. Optimize processing algorithms
4. Reduce concurrent processing
5. Implement rate limiting

### Issue: Memory Leaks

**Symptoms**:
- Memory usage continuously increasing
- Services being killed by OOM

**Diagnosis**:
```bash
# Monitor memory over time
watch -n 5 'docker stats --no-stream'

# Check for memory leaks in Python
docker exec title-chain-api python -m memory_profiler src/main.py
```

**Solutions**:
1. Implement proper resource cleanup
2. Use context managers for connections
3. Clear caches periodically
4. Restart services on schedule
5. Profile code for memory leaks

## Data Issues

### Issue: Missing Documents

**Symptoms**:
- Documents not appearing in system
- Upload successful but document not found

**Diagnosis**:
```bash
# Check document records
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT document_id, status, uploaded_at FROM documents ORDER BY uploaded_at DESC LIMIT 10;"

# Check MinIO storage
docker exec title-chain-minio-prod mc ls local/title-documents/
```

**Solutions**:
1. Verify document was uploaded successfully
2. Check storage service logs
3. Verify MinIO bucket exists
4. Check document processing status
5. Retry upload if failed

### Issue: Inconsistent Data Between Databases

**Symptoms**:
- Data in PostgreSQL doesn't match Neo4j
- Missing relationships in graph

**Diagnosis**:
```bash
# Compare record counts
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT COUNT(*) FROM entities;"

docker exec title-chain-neo4j-prod cypher-shell -u neo4j -p password \
  "MATCH (e:Entity) RETURN count(e)"
```

**Solutions**:
1. Run data synchronization script
2. Check for failed transactions
3. Verify message queue processing
4. Implement data validation checks
5. Restore from backup if necessary

### Issue: Duplicate Records

**Symptoms**:
- Same document processed multiple times
- Duplicate entities in database

**Diagnosis**:
```bash
# Find duplicate documents
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT property_id, original_filename, COUNT(*) FROM documents GROUP BY property_id, original_filename HAVING COUNT(*) > 1;"
```

**Solutions**:
1. Implement idempotency checks
2. Add unique constraints
3. Clean up duplicates with SQL
4. Review message queue retry logic
5. Implement deduplication logic

## Network and Connectivity

### Issue: Service Cannot Connect to Another Service

**Symptoms**:
- Connection refused errors
- Timeout errors

**Diagnosis**:
```bash
# Test connectivity between containers
docker exec title-chain-api ping rabbitmq
docker exec title-chain-api nc -zv postgres 5432

# Check network configuration
docker network inspect title-chain-network
```

**Solutions**:
1. Verify services are on same network
2. Check service names in configuration
3. Verify ports are exposed correctly
4. Check firewall rules
5. Restart networking: `docker-compose down && docker-compose up -d`

### Issue: External API Access Blocked

**Symptoms**:
- Cannot access API from outside
- Connection timeout from external clients

**Diagnosis**:
```bash
# Check if port is listening
netstat -tulpn | grep 8000

# Test from host
curl http://localhost:8000/health

# Check firewall
sudo ufw status
```

**Solutions**:
1. Verify port mapping in docker-compose
2. Check firewall rules
3. Verify ingress configuration (Kubernetes)
4. Check load balancer configuration
5. Verify DNS resolution

## Debugging Tools

### Log Analysis

```bash
# Tail all logs
docker-compose logs -f

# Filter by service
docker-compose logs -f api

# Search logs
docker-compose logs | grep ERROR

# Kubernetes logs
kubectl logs -n title-chain -l app=title-chain-api --tail=100 -f
```

### Database Queries

```bash
# PostgreSQL interactive shell
docker exec -it title-chain-postgres-prod psql -U postgres -d title_chain

# Neo4j interactive shell
docker exec -it title-chain-neo4j-prod cypher-shell -u neo4j -p password

# Useful PostgreSQL queries
SELECT * FROM documents WHERE processing_status = 'failed';
SELECT * FROM pg_stat_activity WHERE state = 'active';
```

### Message Queue Inspection

```bash
# List queues
docker exec title-chain-rabbitmq-prod rabbitmqctl list_queues

# List exchanges
docker exec title-chain-rabbitmq-prod rabbitmqctl list_exchanges

# List bindings
docker exec title-chain-rabbitmq-prod rabbitmqctl list_bindings
```

### Performance Profiling

```bash
# Python profiling
docker exec title-chain-api python -m cProfile -o profile.stats src/main.py

# Memory profiling
docker exec title-chain-api python -m memory_profiler src/main.py

# Database query profiling
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "EXPLAIN ANALYZE SELECT * FROM documents WHERE property_id = 'test';"
```

### Container Inspection

```bash
# Inspect container
docker inspect title-chain-api

# Check container resources
docker stats title-chain-api

# Execute commands in container
docker exec -it title-chain-api bash

# Check environment variables
docker exec title-chain-api env
```

## Getting Additional Help

If issues persist after following this guide:

1. **Collect Diagnostic Information**:
   ```bash
   # Save all logs
   docker-compose logs > logs.txt
   
   # Save system info
   docker info > docker-info.txt
   docker-compose ps > services.txt
   ```

2. **Check Documentation**:
   - Review [DEPLOYMENT.md](DEPLOYMENT.md)
   - Check API documentation at `/docs`
   - Review requirements document

3. **Contact Support**:
   - Include diagnostic information
   - Describe steps to reproduce
   - Include error messages and logs
   - Specify environment details

4. **Report Bugs**:
   - Create GitHub issue with details
   - Include reproduction steps
   - Attach relevant logs
   - Specify version information

---

**Document Version**: 1.0.0  
**Last Updated**: 2024  
**Maintained By**: Title Chain Development Team
