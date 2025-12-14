# Operations Guide

This guide provides operational procedures for managing the Title Chain Automation System in production.

## Table of Contents

- [Daily Operations](#daily-operations)
- [Monitoring](#monitoring)
- [Backup and Recovery](#backup-and-recovery)
- [Scaling Operations](#scaling-operations)
- [Maintenance Procedures](#maintenance-procedures)
- [Incident Response](#incident-response)

## Daily Operations

### Morning Health Check

Perform these checks at the start of each day:

```bash
# 1. Check all services are running
docker-compose -f docker-compose.prod.yml ps

# 2. Check API health
curl http://localhost:8000/health

# 3. Check message queue status
docker exec title-chain-rabbitmq-prod rabbitmqctl list_queues name messages

# 4. Check disk space
df -h

# 5. Review overnight logs for errors
docker-compose logs --since 24h | grep -i error
```

### Processing Queue Management

Monitor and manage document processing queues:

```bash
# Check queue depths
docker exec title-chain-rabbitmq-prod rabbitmqctl list_queues name messages consumers

# Check processing status
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT processing_status, COUNT(*) FROM documents GROUP BY processing_status;"

# Identify stuck documents
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT document_id, processing_status, updated_at FROM documents 
   WHERE processing_status IN ('ocr_processing', 'nlp_processing') 
   AND updated_at < NOW() - INTERVAL '1 hour';"
```

### Log Review

Review logs for issues:

```bash
# Check for errors in last hour
docker-compose logs --since 1h | grep -i "error\|exception\|failed"

# Check API errors
docker-compose logs api --since 1h | grep "ERROR"

# Check agent errors
docker-compose logs ocr-agent nlp-agent --since 1h | grep "ERROR"
```

## Monitoring

### Key Metrics to Monitor

#### 1. System Health Metrics

**API Service**:
- Response time (target: <500ms for simple requests)
- Error rate (target: <1%)
- Request throughput
- Active connections

**Agents**:
- Processing rate (documents/minute)
- Queue depth
- Error rate
- Resource utilization

**Infrastructure**:
- CPU usage (alert if >80%)
- Memory usage (alert if >85%)
- Disk usage (alert if >80%)
- Network throughput

#### 2. Performance Metrics (Requirements 10.1, 10.2)

```bash
# Check processing times
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT 
    CASE 
      WHEN document_count < 50 THEN 'small'
      WHEN document_count BETWEEN 50 AND 200 THEN 'large'
      ELSE 'extra_large'
    END as file_size,
    AVG(processing_time_seconds) as avg_time,
    MAX(processing_time_seconds) as max_time,
    COUNT(*) as count
  FROM processing_metrics
  WHERE created_at > NOW() - INTERVAL '24 hours'
  GROUP BY file_size;"
```

**Targets**:
- Small files (<50 docs): <600 seconds (10 minutes)
- Large files (50-200 docs): <1800 seconds (30 minutes)

#### 3. Business Metrics

```bash
# Documents processed today
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT COUNT(*) FROM documents WHERE DATE(uploaded_at) = CURRENT_DATE;"

# Properties processed today
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT COUNT(DISTINCT property_id) FROM documents WHERE DATE(uploaded_at) = CURRENT_DATE;"

# Success rate
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT 
    processing_status,
    COUNT(*) as count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) as percentage
  FROM documents
  WHERE DATE(uploaded_at) = CURRENT_DATE
  GROUP BY processing_status;"
```

### Monitoring Tools Setup

#### Prometheus Metrics (Optional)

Add to `docker-compose.prod.yml`:

```yaml
prometheus:
  image: prom/prometheus:latest
  ports:
    - "9090:9090"
  volumes:
    - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml
    - prometheus_data:/prometheus
  command:
    - '--config.file=/etc/prometheus/prometheus.yml'
```

#### Grafana Dashboard (Optional)

```yaml
grafana:
  image: grafana/grafana:latest
  ports:
    - "3000:3000"
  environment:
    - GF_SECURITY_ADMIN_PASSWORD=admin
  volumes:
    - grafana_data:/var/lib/grafana
```

### Alert Configuration

Set up alerts for critical conditions:

1. **Service Down**: Any service unavailable for >5 minutes
2. **High Error Rate**: Error rate >5% for >10 minutes
3. **Queue Backup**: Queue depth >1000 messages
4. **Slow Processing**: Processing time exceeds thresholds
5. **Resource Exhaustion**: CPU/Memory/Disk >90%
6. **Database Issues**: Connection failures or slow queries

## Backup and Recovery

### Backup Strategy

#### PostgreSQL Backups

**Daily Full Backup**:
```bash
#!/bin/bash
# backup-postgres.sh
BACKUP_DIR="/backups/postgres"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/title_chain_$DATE.sql"

docker exec title-chain-postgres-prod pg_dump -U postgres title_chain > $BACKUP_FILE
gzip $BACKUP_FILE

# Keep last 30 days
find $BACKUP_DIR -name "*.sql.gz" -mtime +30 -delete

echo "Backup completed: $BACKUP_FILE.gz"
```

**Schedule with cron**:
```bash
0 2 * * * /opt/scripts/backup-postgres.sh >> /var/log/postgres-backup.log 2>&1
```

#### Neo4j Backups

**Daily Backup**:
```bash
#!/bin/bash
# backup-neo4j.sh
BACKUP_DIR="/backups/neo4j"
DATE=$(date +%Y%m%d_%H%M%S)

docker exec title-chain-neo4j-prod neo4j-admin database dump neo4j \
  --to-path=/backups --overwrite

docker cp title-chain-neo4j-prod:/backups/neo4j.dump \
  $BACKUP_DIR/neo4j_$DATE.dump

gzip $BACKUP_DIR/neo4j_$DATE.dump

# Keep last 30 days
find $BACKUP_DIR -name "*.dump.gz" -mtime +30 -delete

echo "Backup completed: neo4j_$DATE.dump.gz"
```

#### MinIO Backups

**Continuous Replication**:
```bash
# Set up MinIO mirror to backup location
docker exec title-chain-minio-prod mc mirror \
  local/title-documents \
  backup/title-documents
```

**Scheduled Backup**:
```bash
#!/bin/bash
# backup-minio.sh
BACKUP_DIR="/backups/minio"
DATE=$(date +%Y%m%d_%H%M%S)

docker exec title-chain-minio-prod mc mirror \
  local/title-documents \
  $BACKUP_DIR/$DATE/

echo "Backup completed: $BACKUP_DIR/$DATE"
```

### Recovery Procedures

#### PostgreSQL Recovery

```bash
# 1. Stop services
docker-compose -f docker-compose.prod.yml stop api ocr-agent nlp-agent

# 2. Restore database
gunzip -c /backups/postgres/title_chain_20240101_020000.sql.gz | \
  docker exec -i title-chain-postgres-prod psql -U postgres -d title_chain

# 3. Verify data
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT COUNT(*) FROM documents;"

# 4. Restart services
docker-compose -f docker-compose.prod.yml start api ocr-agent nlp-agent
```

#### Neo4j Recovery

```bash
# 1. Stop Neo4j
docker-compose -f docker-compose.prod.yml stop neo4j

# 2. Copy backup file
docker cp /backups/neo4j/neo4j_20240101_020000.dump.gz \
  title-chain-neo4j-prod:/backups/neo4j.dump.gz

# 3. Restore database
docker exec title-chain-neo4j-prod gunzip /backups/neo4j.dump.gz
docker exec title-chain-neo4j-prod neo4j-admin database load neo4j \
  --from-path=/backups --overwrite

# 4. Start Neo4j
docker-compose -f docker-compose.prod.yml start neo4j
```

#### MinIO Recovery

```bash
# Restore from backup
docker exec title-chain-minio-prod mc mirror \
  /backups/minio/20240101_020000/ \
  local/title-documents
```

### Disaster Recovery Plan

#### Complete System Recovery

1. **Prepare New Environment**:
   ```bash
   # Install Docker and Docker Compose
   # Clone repository
   # Copy production environment file
   ```

2. **Restore Infrastructure**:
   ```bash
   # Start infrastructure services
   docker-compose -f docker-compose.prod.yml up -d rabbitmq postgres neo4j minio
   
   # Wait for services to be ready
   sleep 60
   ```

3. **Restore Data**:
   ```bash
   # Restore PostgreSQL
   gunzip -c /backups/postgres/latest.sql.gz | \
     docker exec -i title-chain-postgres-prod psql -U postgres -d title_chain
   
   # Restore Neo4j
   # (follow Neo4j recovery procedure above)
   
   # Restore MinIO
   # (follow MinIO recovery procedure above)
   ```

4. **Start Application Services**:
   ```bash
   docker-compose -f docker-compose.prod.yml up -d api ocr-agent nlp-agent
   ```

5. **Verify System**:
   ```bash
   # Check health
   curl http://localhost:8000/health
   
   # Verify data
   # Run smoke tests
   ```

#### Recovery Time Objectives (RTO)

- **Critical Services**: 1 hour
- **Full System**: 4 hours
- **Data Loss (RPO)**: 24 hours (daily backups)

## Scaling Operations

### Horizontal Scaling

#### Docker Compose

```bash
# Scale OCR agents
docker-compose -f docker-compose.prod.yml up -d --scale ocr-agent=4

# Scale NLP agents
docker-compose -f docker-compose.prod.yml up -d --scale nlp-agent=3

# Scale API
docker-compose -f docker-compose.prod.yml up -d --scale api=3
```

#### Kubernetes

```bash
# Scale OCR agents
kubectl scale deployment title-chain-ocr-agent -n title-chain --replicas=4

# Scale NLP agents
kubectl scale deployment title-chain-nlp-agent -n title-chain --replicas=3

# Scale API
kubectl scale deployment title-chain-api -n title-chain --replicas=5
```

### Vertical Scaling

Update resource limits in configuration files:

**Docker Compose** (`docker-compose.prod.yml`):
```yaml
services:
  ocr-agent:
    deploy:
      resources:
        limits:
          cpus: '4.0'
          memory: 4G
```

**Kubernetes** (`k8s/ocr-agent-deployment.yaml`):
```yaml
resources:
  limits:
    memory: "4Gi"
    cpu: "4000m"
```

Apply changes:
```bash
# Docker Compose
docker-compose -f docker-compose.prod.yml up -d

# Kubernetes
kubectl apply -f k8s/ocr-agent-deployment.yaml
```

### Auto-Scaling (Kubernetes)

HPA is already configured in deployment manifests. Monitor with:

```bash
# Check HPA status
kubectl get hpa -n title-chain

# Describe HPA
kubectl describe hpa title-chain-api-hpa -n title-chain
```

## Maintenance Procedures

### Routine Maintenance

#### Weekly Tasks

1. **Database Maintenance**:
   ```bash
   # PostgreSQL vacuum and analyze
   docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c "VACUUM ANALYZE;"
   
   # Check database size
   docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
     "SELECT pg_size_pretty(pg_database_size('title_chain'));"
   ```

2. **Log Rotation**:
   ```bash
   # Rotate Docker logs
   docker-compose -f docker-compose.prod.yml logs --no-log-prefix > /backups/logs/$(date +%Y%m%d).log
   
   # Clear old logs
   find /backups/logs -name "*.log" -mtime +30 -delete
   ```

3. **Cleanup Old Data**:
   ```bash
   # Archive old documents (>1 year)
   docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
     "UPDATE documents SET archived = true 
      WHERE uploaded_at < NOW() - INTERVAL '1 year' AND processing_status = 'completed';"
   ```

#### Monthly Tasks

1. **Security Updates**:
   ```bash
   # Update base images
   docker-compose -f docker-compose.prod.yml pull
   
   # Rebuild application images
   docker-compose -f docker-compose.prod.yml build --no-cache
   
   # Restart with new images
   docker-compose -f docker-compose.prod.yml up -d
   ```

2. **Performance Review**:
   - Review processing time metrics
   - Analyze slow queries
   - Check resource utilization trends
   - Plan capacity adjustments

3. **Backup Verification**:
   ```bash
   # Test restore on staging environment
   # Verify data integrity
   # Document any issues
   ```

### Planned Downtime

For maintenance requiring downtime:

1. **Schedule Maintenance Window**:
   - Notify users 48 hours in advance
   - Choose low-traffic period
   - Prepare rollback plan

2. **Pre-Maintenance**:
   ```bash
   # Create backup
   /opt/scripts/backup-postgres.sh
   /opt/scripts/backup-neo4j.sh
   /opt/scripts/backup-minio.sh
   
   # Document current state
   docker-compose ps > pre-maintenance-state.txt
   ```

3. **Perform Maintenance**:
   ```bash
   # Stop services
   docker-compose -f docker-compose.prod.yml down
   
   # Perform maintenance tasks
   # ...
   
   # Start services
   docker-compose -f docker-compose.prod.yml up -d
   ```

4. **Post-Maintenance Verification**:
   ```bash
   # Check all services
   docker-compose ps
   
   # Run health checks
   curl http://localhost:8000/health
   
   # Monitor logs
   docker-compose logs -f
   ```

### Rolling Updates (Zero Downtime)

#### Kubernetes Rolling Update

```bash
# Update image
kubectl set image deployment/title-chain-api \
  api=your-registry/title-chain-api:1.1.0 \
  -n title-chain

# Monitor rollout
kubectl rollout status deployment/title-chain-api -n title-chain

# Rollback if needed
kubectl rollout undo deployment/title-chain-api -n title-chain
```

#### Docker Compose Blue-Green Deployment

```bash
# Start new version (green)
docker-compose -f docker-compose.prod-green.yml up -d

# Verify green environment
curl http://localhost:8001/health

# Switch traffic (update load balancer)
# ...

# Stop old version (blue)
docker-compose -f docker-compose.prod.yml down
```

## Incident Response

### Incident Severity Levels

**P1 - Critical**:
- Complete system outage
- Data loss or corruption
- Security breach
- Response time: Immediate

**P2 - High**:
- Partial system outage
- Significant performance degradation
- Processing failures affecting multiple users
- Response time: 1 hour

**P3 - Medium**:
- Minor functionality issues
- Performance degradation for some users
- Non-critical errors
- Response time: 4 hours

**P4 - Low**:
- Cosmetic issues
- Feature requests
- Documentation updates
- Response time: Next business day

### Incident Response Procedure

1. **Detection and Alert**:
   - Automated monitoring alerts
   - User reports
   - Log analysis

2. **Initial Response**:
   ```bash
   # Assess situation
   docker-compose ps
   curl http://localhost:8000/health
   docker-compose logs --tail=100
   
   # Document incident
   # Create incident ticket
   ```

3. **Diagnosis**:
   - Review logs
   - Check metrics
   - Identify root cause
   - Refer to [TROUBLESHOOTING.md](TROUBLESHOOTING.md)

4. **Resolution**:
   - Apply fix
   - Verify resolution
   - Monitor for recurrence

5. **Post-Incident**:
   - Document root cause
   - Update runbooks
   - Implement preventive measures
   - Conduct post-mortem if P1/P2

### Common Incident Scenarios

#### Scenario 1: API Service Down

```bash
# Quick fix: Restart service
docker-compose restart api

# If restart fails, check logs
docker-compose logs api --tail=100

# Check dependencies
docker-compose ps postgres rabbitmq

# Escalate if not resolved in 15 minutes
```

#### Scenario 2: Processing Queue Backed Up

```bash
# Check queue depth
docker exec title-chain-rabbitmq-prod rabbitmqctl list_queues

# Scale up agents
docker-compose up -d --scale ocr-agent=4 --scale nlp-agent=3

# Monitor progress
watch -n 10 'docker exec title-chain-rabbitmq-prod rabbitmqctl list_queues'
```

#### Scenario 3: Database Performance Issues

```bash
# Check active queries
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT pid, query, state FROM pg_stat_activity WHERE state = 'active';"

# Kill long-running queries if safe
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c \
  "SELECT pg_terminate_backend(pid) FROM pg_stat_activity 
   WHERE state = 'active' AND query_start < NOW() - INTERVAL '10 minutes';"

# Run maintenance
docker exec title-chain-postgres-prod psql -U postgres -d title_chain -c "VACUUM ANALYZE;"
```

### Emergency Contacts

Maintain an up-to-date contact list:

- **On-Call Engineer**: [Contact Info]
- **Database Administrator**: [Contact Info]
- **Infrastructure Team**: [Contact Info]
- **Security Team**: [Contact Info]
- **Management**: [Contact Info]

---

**Document Version**: 1.0.0  
**Last Updated**: 2024  
**Maintained By**: Title Chain Development Team
