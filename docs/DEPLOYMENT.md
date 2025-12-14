# Deployment Guide

This guide provides comprehensive instructions for deploying the Title Chain Automation System in production environments.

> **📚 Related Documentation**:
> - For deployment checklist, see [DEPLOYMENT_CHECKLIST.md](DEPLOYMENT_CHECKLIST.md)
> - For detailed environment variable reference, see [ENVIRONMENT_VARIABLES.md](ENVIRONMENT_VARIABLES.md)
> - For configuration examples and tuning, see [CONFIGURATION_GUIDE.md](CONFIGURATION_GUIDE.md)
> - For operational procedures, see [OPERATIONS.md](OPERATIONS.md)
> - For troubleshooting, see [TROUBLESHOOTING.md](TROUBLESHOOTING.md)

## Table of Contents

- [Prerequisites](#prerequisites)
- [Environment Configuration](#environment-configuration)
- [Deployment Options](#deployment-options)
  - [Docker Compose Deployment](#docker-compose-deployment)
  - [Kubernetes Deployment](#kubernetes-deployment)
- [Post-Deployment Steps](#post-deployment-steps)
- [Monitoring and Maintenance](#monitoring-and-maintenance)
- [Troubleshooting](#troubleshooting)
- [Additional Resources](#additional-resources)

## Prerequisites

### System Requirements

- **CPU**: Minimum 8 cores (16 cores recommended for production)
- **Memory**: Minimum 16GB RAM (32GB recommended for production)
- **Storage**: Minimum 200GB SSD (500GB+ recommended for production)
- **Network**: Stable internet connection with sufficient bandwidth

### Software Requirements

#### For Docker Compose Deployment
- Docker Engine 24.0+
- Docker Compose 2.20+
- Linux/Unix-based OS (Ubuntu 22.04 LTS recommended)

#### For Kubernetes Deployment
- Kubernetes cluster 1.27+
- kubectl CLI tool
- Helm 3.12+ (optional, for package management)
- Container registry access (Docker Hub, AWS ECR, GCR, etc.)

### External Services (Optional)
- SSL/TLS certificates (Let's Encrypt recommended)
- External secret management (HashiCorp Vault, AWS Secrets Manager, etc.)
- Monitoring stack (Prometheus, Grafana)
- Log aggregation (ELK Stack, Loki)

## Environment Configuration

### 1. Create Production Environment File

```bash
# Copy the production environment template
cp .env.production.example .env.production

# Edit with your production values
nano .env.production
```

### 2. Required Configuration Changes

**CRITICAL**: Update all `CHANGE_ME` values with strong, unique passwords:

```bash
# Generate strong passwords
openssl rand -base64 32
```

Update these critical values:
- `RABBITMQ_PASSWORD`
- `POSTGRES_PASSWORD`
- `NEO4J_PASSWORD`
- `MINIO_SECRET_KEY`
- `SECRET_KEY`

### 3. Environment Variables Reference

#### Application Settings
| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `APP_NAME` | Application name | Title Chain Automation System | Yes |
| `ENVIRONMENT` | Environment (production/staging) | production | Yes |
| `DEBUG` | Debug mode (false in production) | false | Yes |
| `LOG_LEVEL` | Logging level (INFO/WARNING/ERROR) | INFO | Yes |

#### API Configuration
| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `API_HOST` | API bind address | 0.0.0.0 | Yes |
| `API_PORT` | API port | 8000 | Yes |
| `API_PREFIX` | API route prefix | /api | Yes |

#### RabbitMQ Configuration
| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `RABBITMQ_HOST` | RabbitMQ hostname | rabbitmq | Yes |
| `RABBITMQ_PORT` | RabbitMQ port | 5672 | Yes |
| `RABBITMQ_USER` | RabbitMQ username | admin | Yes |
| `RABBITMQ_PASSWORD` | RabbitMQ password | - | Yes |
| `RABBITMQ_EXCHANGE` | Exchange name | title_chain_exchange | Yes |

#### PostgreSQL Configuration
| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `POSTGRES_HOST` | PostgreSQL hostname | postgres | Yes |
| `POSTGRES_PORT` | PostgreSQL port | 5432 | Yes |
| `POSTGRES_DB` | Database name | title_chain | Yes |
| `POSTGRES_USER` | Database username | postgres | Yes |
| `POSTGRES_PASSWORD` | Database password | - | Yes |
| `DATABASE_URL` | Full connection string | - | Yes |

#### Neo4j Configuration
| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `NEO4J_URI` | Neo4j connection URI | bolt://neo4j:7687 | Yes |
| `NEO4J_USER` | Neo4j username | neo4j | Yes |
| `NEO4J_PASSWORD` | Neo4j password | - | Yes |
| `NEO4J_DATABASE` | Database name | neo4j | Yes |

#### MinIO/S3 Configuration
| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `MINIO_ENDPOINT` | MinIO endpoint | minio:9000 | Yes |
| `MINIO_ACCESS_KEY` | Access key | minioadmin | Yes |
| `MINIO_SECRET_KEY` | Secret key | - | Yes |
| `MINIO_BUCKET` | Bucket name | title-documents | Yes |
| `MINIO_SECURE` | Use HTTPS | false | Yes |

#### Performance Configuration (Requirements 10.1, 10.2)
| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `MAX_WORKERS` | Parallel processing workers | 4 | Yes |
| `PROCESSING_TIMEOUT` | Processing timeout (seconds) | 300 | Yes |
| `SMALL_FILE_THRESHOLD` | Small file document count | 50 | Yes |
| `SMALL_FILE_TIMEOUT` | Small file timeout (seconds) | 600 | Yes |
| `LARGE_FILE_THRESHOLD` | Large file document count | 200 | Yes |
| `LARGE_FILE_TIMEOUT` | Large file timeout (seconds) | 1800 | Yes |

## Deployment Options

### Docker Compose Deployment

Best for: Single-server deployments, staging environments, small-scale production

#### 1. Build Images

```bash
# Build all images
docker-compose -f docker-compose.prod.yml build

# Or build individually
docker build -t title-chain-api:latest -f Dockerfile .
docker build -t title-chain-ocr-agent:latest -f Dockerfile.ocr .
docker build -t title-chain-nlp-agent:latest -f Dockerfile.nlp .
```

#### 2. Start Services

```bash
# Start all services
docker-compose -f docker-compose.prod.yml up -d

# Check service status
docker-compose -f docker-compose.prod.yml ps

# View logs
docker-compose -f docker-compose.prod.yml logs -f
```

#### 3. Initialize Databases

```bash
# Run database migrations
docker-compose -f docker-compose.prod.yml exec api alembic upgrade head

# Initialize Neo4j schema
docker-compose -f docker-compose.prod.yml exec api python scripts/init_neo4j.py

# Create MinIO bucket
docker-compose -f docker-compose.prod.yml exec api python scripts/init_databases.py
```

#### 4. Verify Deployment

```bash
# Check API health
curl http://localhost:8000/health

# Check API documentation
curl http://localhost:8000/docs
```

### Kubernetes Deployment

Best for: Multi-server deployments, high-availability production, auto-scaling requirements

#### 1. Prepare Container Images

```bash
# Build and tag images
docker build -t your-registry/title-chain-api:1.0.0 -f Dockerfile .
docker build -t your-registry/title-chain-ocr-agent:1.0.0 -f Dockerfile.ocr .
docker build -t your-registry/title-chain-nlp-agent:1.0.0 -f Dockerfile.nlp .

# Push to registry
docker push your-registry/title-chain-api:1.0.0
docker push your-registry/title-chain-ocr-agent:1.0.0
docker push your-registry/title-chain-nlp-agent:1.0.0
```

#### 2. Update Kubernetes Manifests

Edit image references in deployment files:
- `k8s/api-deployment.yaml`
- `k8s/ocr-agent-deployment.yaml`
- `k8s/nlp-agent-deployment.yaml`

```yaml
# Example
image: your-registry/title-chain-api:1.0.0
```

#### 3. Update Secrets

```bash
# Create namespace
kubectl apply -f k8s/namespace.yaml

# Update secrets with production values
kubectl create secret generic title-chain-secrets \
  --from-literal=RABBITMQ_PASSWORD='your-strong-password' \
  --from-literal=POSTGRES_PASSWORD='your-strong-password' \
  --from-literal=NEO4J_PASSWORD='your-strong-password' \
  --from-literal=MINIO_SECRET_KEY='your-strong-password' \
  --from-literal=SECRET_KEY='your-strong-secret-key' \
  --namespace=title-chain \
  --dry-run=client -o yaml | kubectl apply -f -
```

#### 4. Deploy Infrastructure Services

```bash
# Deploy in order
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/rabbitmq-deployment.yaml
kubectl apply -f k8s/postgres-deployment.yaml
kubectl apply -f k8s/neo4j-deployment.yaml
kubectl apply -f k8s/minio-deployment.yaml

# Wait for services to be ready
kubectl wait --for=condition=ready pod -l app=rabbitmq -n title-chain --timeout=300s
kubectl wait --for=condition=ready pod -l app=postgres -n title-chain --timeout=300s
kubectl wait --for=condition=ready pod -l app=neo4j -n title-chain --timeout=300s
kubectl wait --for=condition=ready pod -l app=minio -n title-chain --timeout=300s
```

#### 5. Deploy Application Services

```bash
# Deploy agents and API
kubectl apply -f k8s/ocr-agent-deployment.yaml
kubectl apply -f k8s/nlp-agent-deployment.yaml
kubectl apply -f k8s/api-deployment.yaml

# Wait for deployments
kubectl wait --for=condition=available deployment/title-chain-api -n title-chain --timeout=300s
```

#### 6. Configure Ingress

Update `k8s/ingress.yaml` with your domain:

```yaml
spec:
  tls:
  - hosts:
    - api.yourdomain.com
  rules:
  - host: api.yourdomain.com
```

Deploy ingress:

```bash
kubectl apply -f k8s/ingress.yaml
```

#### 7. Initialize Databases

```bash
# Get API pod name
API_POD=$(kubectl get pod -n title-chain -l app=title-chain-api -o jsonpath='{.items[0].metadata.name}')

# Run migrations
kubectl exec -n title-chain $API_POD -- alembic upgrade head

# Initialize Neo4j
kubectl exec -n title-chain $API_POD -- python scripts/init_neo4j.py

# Initialize MinIO
kubectl exec -n title-chain $API_POD -- python scripts/init_databases.py
```

#### 8. Verify Deployment

```bash
# Check pod status
kubectl get pods -n title-chain

# Check service endpoints
kubectl get svc -n title-chain

# Check logs
kubectl logs -n title-chain -l app=title-chain-api --tail=100

# Test API health
kubectl port-forward -n title-chain svc/title-chain-api-service 8000:8000
curl http://localhost:8000/health
```

## Post-Deployment Steps

### 1. Configure Monitoring

Set up monitoring for:
- Application health endpoints
- Resource utilization (CPU, memory, disk)
- Message queue depth
- Database connections
- Processing times

### 2. Configure Backups

#### PostgreSQL Backups
```bash
# Automated daily backups
0 2 * * * docker exec title-chain-postgres-prod pg_dump -U postgres title_chain > /backups/postgres_$(date +\%Y\%m\%d).sql
```

#### Neo4j Backups
```bash
# Automated daily backups
0 3 * * * docker exec title-chain-neo4j-prod neo4j-admin database dump neo4j --to-path=/backups
```

#### MinIO Backups
Configure MinIO bucket replication or use `mc mirror` for backups.

### 3. Configure Log Rotation

Ensure Docker/Kubernetes log rotation is configured to prevent disk space issues.

### 4. Set Up Alerts

Configure alerts for:
- Service downtime
- High error rates
- Processing timeouts
- Resource exhaustion
- Database connection failures

### 5. Performance Tuning

Monitor and adjust based on load:
- Increase agent replicas for higher throughput
- Adjust resource limits based on actual usage
- Tune database connection pools
- Configure message queue prefetch counts

## Monitoring and Maintenance

### Health Checks

#### API Health Endpoint
```bash
curl http://your-api-endpoint/health
```

Expected response:
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "services": {
    "database": "connected",
    "message_queue": "connected",
    "storage": "connected"
  }
}
```

### Performance Monitoring

Monitor these key metrics:

1. **Processing Times** (Requirements 10.1, 10.2)
   - Small files (<50 docs): Target <10 minutes
   - Large files (50-200 docs): Target <30 minutes

2. **Resource Utilization**
   - CPU usage per service
   - Memory usage per service
   - Disk I/O rates
   - Network throughput

3. **Queue Metrics**
   - Message queue depth
   - Message processing rate
   - Failed message count

### Regular Maintenance Tasks

#### Daily
- Check service health status
- Review error logs
- Monitor disk space

#### Weekly
- Review performance metrics
- Check backup integrity
- Update security patches

#### Monthly
- Database maintenance (VACUUM, ANALYZE)
- Review and optimize queries
- Capacity planning review

### Scaling Guidelines

#### Horizontal Scaling

**Docker Compose:**
```bash
docker-compose -f docker-compose.prod.yml up -d --scale ocr-agent=4 --scale nlp-agent=3
```

**Kubernetes:**
```bash
kubectl scale deployment title-chain-ocr-agent -n title-chain --replicas=4
kubectl scale deployment title-chain-nlp-agent -n title-chain --replicas=3
```

#### Vertical Scaling

Update resource limits in deployment configurations and restart services.

## Troubleshooting

### Common Issues

#### 1. Service Won't Start

**Symptoms**: Container exits immediately or fails health checks

**Diagnosis**:
```bash
# Docker Compose
docker-compose -f docker-compose.prod.yml logs service-name

# Kubernetes
kubectl logs -n title-chain pod-name
kubectl describe pod -n title-chain pod-name
```

**Common Causes**:
- Missing or incorrect environment variables
- Database connection failures
- Insufficient resources
- Port conflicts

**Solutions**:
- Verify all required environment variables are set
- Check database connectivity
- Increase resource limits
- Check for port conflicts with `netstat -tulpn`

#### 2. Database Connection Errors

**Symptoms**: "Connection refused" or "Authentication failed" errors

**Diagnosis**:
```bash
# Test PostgreSQL connection
docker exec -it title-chain-postgres-prod psql -U postgres -d title_chain

# Test Neo4j connection
docker exec -it title-chain-neo4j-prod cypher-shell -u neo4j -p password
```

**Solutions**:
- Verify database services are running
- Check credentials in environment variables
- Ensure network connectivity between services
- Check firewall rules

#### 3. Message Queue Issues

**Symptoms**: Messages not being processed, queue depth increasing

**Diagnosis**:
```bash
# Check RabbitMQ management UI
http://localhost:15672

# Check queue status
docker exec title-chain-rabbitmq-prod rabbitmqctl list_queues
```

**Solutions**:
- Restart agent services
- Check agent logs for errors
- Verify RabbitMQ credentials
- Increase agent replicas if queue is backing up

#### 4. OCR Processing Failures

**Symptoms**: Documents stuck in "ocr_processing" status

**Diagnosis**:
```bash
# Check OCR agent logs
docker-compose -f docker-compose.prod.yml logs ocr-agent

# Verify Tesseract installation
docker exec title-chain-ocr-agent tesseract --version
```

**Solutions**:
- Verify Tesseract is installed correctly
- Check document format compatibility
- Increase OCR agent memory limits
- Review OCR confidence thresholds

#### 5. High Memory Usage

**Symptoms**: Services being killed by OOM killer

**Diagnosis**:
```bash
# Check memory usage
docker stats

# Kubernetes
kubectl top pods -n title-chain
```

**Solutions**:
- Increase memory limits
- Reduce MAX_WORKERS setting
- Implement memory profiling
- Check for memory leaks in application code

#### 6. Slow Processing Times

**Symptoms**: Processing exceeds performance requirements (10.1, 10.2)

**Diagnosis**:
- Check performance monitoring dashboard
- Review processing logs
- Analyze database query performance

**Solutions**:
- Scale up agent replicas
- Optimize database queries
- Increase parallel processing workers
- Review and optimize OCR/NLP models
- Check network latency between services

#### 7. Storage Issues

**Symptoms**: "No space left on device" errors

**Diagnosis**:
```bash
# Check disk usage
df -h

# Check Docker volumes
docker system df
```

**Solutions**:
- Clean up old logs and temporary files
- Implement log rotation
- Increase storage capacity
- Configure MinIO lifecycle policies

### Getting Help

If you encounter issues not covered in this guide:

1. Check application logs for detailed error messages
2. Review the [GitHub Issues](https://github.com/your-org/title-chain/issues)
3. Contact the development team
4. Review the API documentation at `/docs` endpoint

### Emergency Procedures

#### Complete System Restart

**Docker Compose:**
```bash
docker-compose -f docker-compose.prod.yml down
docker-compose -f docker-compose.prod.yml up -d
```

**Kubernetes:**
```bash
kubectl rollout restart deployment -n title-chain
```

#### Database Recovery

If databases become corrupted:

1. Stop all services
2. Restore from latest backup
3. Verify data integrity
4. Restart services
5. Monitor for issues

#### Rollback Deployment

**Kubernetes:**
```bash
kubectl rollout undo deployment/title-chain-api -n title-chain
kubectl rollout undo deployment/title-chain-ocr-agent -n title-chain
kubectl rollout undo deployment/title-chain-nlp-agent -n title-chain
```

## Security Considerations

### Production Checklist

- [ ] All default passwords changed
- [ ] SSL/TLS certificates configured
- [ ] Firewall rules configured
- [ ] Network segmentation implemented
- [ ] Secrets stored in secure vault
- [ ] Regular security updates scheduled
- [ ] Access logs enabled
- [ ] Intrusion detection configured
- [ ] Backup encryption enabled
- [ ] Disaster recovery plan documented

### Security Best Practices

1. Use strong, unique passwords for all services
2. Enable SSL/TLS for all external connections
3. Implement network policies to restrict inter-service communication
4. Regularly update base images and dependencies
5. Use read-only file systems where possible
6. Run containers as non-root users
7. Implement rate limiting on API endpoints
8. Enable audit logging
9. Regular security scanning of container images
10. Implement secrets rotation policy

## Performance Optimization

### Database Optimization

#### PostgreSQL
```sql
-- Create indexes for common queries
CREATE INDEX idx_documents_property_id ON documents(property_id);
CREATE INDEX idx_documents_status ON documents(processing_status);
CREATE INDEX idx_entities_document_id ON entities(document_id);

-- Regular maintenance
VACUUM ANALYZE;
```

#### Neo4j
```cypher
// Create indexes for common queries
CREATE INDEX property_id_index FOR (p:Property) ON (p.property_id);
CREATE INDEX entity_name_index FOR (e:Entity) ON (e.name);
```

### Caching Strategy

Consider implementing caching for:
- Frequently accessed property data
- Generated title chains
- API responses

### Load Balancing

For high-traffic deployments:
- Use NGINX or HAProxy for load balancing
- Implement sticky sessions if needed
- Configure health checks
- Set up SSL termination at load balancer

## Compliance and Auditing

### Audit Logging

Enable comprehensive audit logging for:
- Document access
- Data modifications
- User actions
- System events

### Data Retention

Configure retention policies based on compliance requirements:
- Document storage duration
- Log retention period
- Backup retention schedule

### Compliance Requirements

Ensure deployment meets relevant compliance standards:
- GDPR (if applicable)
- SOC 2
- Industry-specific regulations

## Additional Resources

### Documentation

- **[DEPLOYMENT_CHECKLIST.md](DEPLOYMENT_CHECKLIST.md)**: Comprehensive checklist for pre-deployment, deployment, post-deployment, and production readiness validation
- **[ENVIRONMENT_VARIABLES.md](ENVIRONMENT_VARIABLES.md)**: Complete reference for all environment variables with descriptions, types, defaults, and security recommendations
- **[CONFIGURATION_GUIDE.md](CONFIGURATION_GUIDE.md)**: Comprehensive configuration guide covering quick start configurations, service-specific settings, performance tuning, and security hardening
- **[OPERATIONS.md](OPERATIONS.md)**: Operational procedures for daily operations, monitoring, backup/recovery, and incident response
- **[TROUBLESHOOTING.md](TROUBLESHOOTING.md)**: Detailed troubleshooting guide for common issues and debugging tools
- **[QUICK_REFERENCE.md](QUICK_REFERENCE.md)**: Quick reference for common commands and operations

### Architecture Documentation

- **[Requirements Document](../.kiro/specs/title-chain-automation/requirements.md)**: System requirements and acceptance criteria
- **[Design Document](../.kiro/specs/title-chain-automation/design.md)**: System architecture and component design
- **[Tasks Document](../.kiro/specs/title-chain-automation/tasks.md)**: Implementation plan and task list

### External Resources

- **Docker Documentation**: https://docs.docker.com/
- **Kubernetes Documentation**: https://kubernetes.io/docs/
- **FastAPI Documentation**: https://fastapi.tiangolo.com/
- **RabbitMQ Documentation**: https://www.rabbitmq.com/documentation.html
- **PostgreSQL Documentation**: https://www.postgresql.org/docs/
- **Neo4j Documentation**: https://neo4j.com/docs/
- **MinIO Documentation**: https://min.io/docs/

### Support and Community

- **GitHub Repository**: [Link to repository]
- **Issue Tracker**: [Link to issues]
- **Documentation Wiki**: [Link to wiki]
- **Team Contact**: [Contact information]

---

**Document Version**: 1.0.0  
**Last Updated**: 2024  
**Maintained By**: Title Chain Development Team
