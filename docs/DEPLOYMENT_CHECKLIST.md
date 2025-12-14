# Deployment Checklist

Use this checklist to ensure all deployment steps are completed correctly for the Title Chain Automation System.

## Pre-Deployment Checklist

### Infrastructure Preparation

- [ ] **System Requirements Met**
  - [ ] CPU: Minimum 8 cores (16 cores for production)
  - [ ] Memory: Minimum 16GB RAM (32GB for production)
  - [ ] Storage: Minimum 200GB SSD (500GB+ for production)
  - [ ] Network: Stable internet connection

- [ ] **Software Installed**
  - [ ] Docker Engine 24.0+ (for Docker Compose)
  - [ ] Docker Compose 2.20+ (for Docker Compose)
  - [ ] Kubernetes 1.27+ (for Kubernetes)
  - [ ] kubectl CLI configured (for Kubernetes)
  - [ ] Container registry access configured

- [ ] **External Services Ready** (if applicable)
  - [ ] SSL/TLS certificates obtained
  - [ ] DNS records configured
  - [ ] Load balancer configured
  - [ ] Monitoring stack ready
  - [ ] Log aggregation ready

### Configuration Preparation

- [ ] **Environment File Created**
  - [ ] Copied from `.env.production.example`
  - [ ] All `CHANGE_ME` values updated
  - [ ] Strong passwords generated (16+ characters)
  - [ ] File permissions restricted (chmod 600)

- [ ] **Passwords Generated**
  - [ ] RABBITMQ_PASSWORD: `openssl rand -base64 32`
  - [ ] POSTGRES_PASSWORD: `openssl rand -base64 32`
  - [ ] NEO4J_PASSWORD: `openssl rand -base64 32`
  - [ ] MINIO_SECRET_KEY: `openssl rand -base64 32`
  - [ ] SECRET_KEY: `openssl rand -base64 32`

- [ ] **Configuration Validated**
  - [ ] All required variables set
  - [ ] Variable types correct
  - [ ] Service hostnames correct
  - [ ] Ports not conflicting

### Security Preparation

- [ ] **Security Settings Configured**
  - [ ] DEBUG set to false
  - [ ] LOG_LEVEL set to WARNING or INFO
  - [ ] MINIO_SECURE set to true (if using SSL)
  - [ ] Strong SECRET_KEY configured
  - [ ] Default passwords changed

- [ ] **Access Control**
  - [ ] Firewall rules configured
  - [ ] Network segmentation implemented
  - [ ] Access logs enabled
  - [ ] User permissions configured

- [ ] **Secrets Management**
  - [ ] Environment files not in version control
  - [ ] Secrets stored in secure vault (production)
  - [ ] Access to secrets restricted
  - [ ] Rotation schedule established

## Docker Compose Deployment Checklist

### Build Phase

- [ ] **Images Built**
  - [ ] API image built: `docker build -t title-chain-api:latest -f Dockerfile .`
  - [ ] OCR agent image built: `docker build -t title-chain-ocr-agent:latest -f Dockerfile.ocr .`
  - [ ] NLP agent image built: `docker build -t title-chain-nlp-agent:latest -f Dockerfile.nlp .`
  - [ ] Images tagged correctly
  - [ ] Images pushed to registry (if using remote registry)

### Deployment Phase

- [ ] **Services Started**
  - [ ] Infrastructure services started: `docker-compose -f docker-compose.prod.yml up -d rabbitmq postgres neo4j minio`
  - [ ] Infrastructure services healthy (wait 60 seconds)
  - [ ] Application services started: `docker-compose -f docker-compose.prod.yml up -d api ocr-agent nlp-agent`
  - [ ] All services running: `docker-compose -f docker-compose.prod.yml ps`

### Initialization Phase

- [ ] **Databases Initialized**
  - [ ] PostgreSQL migrations run: `docker-compose exec api alembic upgrade head`
  - [ ] Neo4j schema initialized: `docker-compose exec api python scripts/init_neo4j.py`
  - [ ] MinIO bucket created: `docker-compose exec api python scripts/init_databases.py`

### Verification Phase

- [ ] **Services Verified**
  - [ ] API health check: `curl http://localhost:8000/health`
  - [ ] API documentation accessible: `curl http://localhost:8000/docs`
  - [ ] RabbitMQ management UI accessible: http://localhost:15672
  - [ ] Neo4j browser accessible: http://localhost:7474
  - [ ] MinIO console accessible: http://localhost:9001

- [ ] **Logs Checked**
  - [ ] No error messages in logs: `docker-compose logs --tail=100`
  - [ ] All services connected to dependencies
  - [ ] No authentication failures

## Kubernetes Deployment Checklist

### Preparation Phase

- [ ] **Container Images Ready**
  - [ ] Images built and tagged with version
  - [ ] Images pushed to container registry
  - [ ] Registry credentials configured in cluster

- [ ] **Manifests Updated**
  - [ ] Image references updated in deployments
  - [ ] Resource limits adjusted for cluster
  - [ ] Ingress domain configured
  - [ ] Storage class configured

### Deployment Phase

- [ ] **Namespace Created**
  - [ ] Namespace created: `kubectl apply -f k8s/namespace.yaml`
  - [ ] Namespace verified: `kubectl get namespace title-chain`

- [ ] **Configuration Applied**
  - [ ] ConfigMap created: `kubectl apply -f k8s/configmap.yaml`
  - [ ] Secrets created: `kubectl apply -f k8s/secrets.yaml`
  - [ ] Secrets verified (no CHANGE_ME values)

- [ ] **Infrastructure Deployed**
  - [ ] RabbitMQ deployed: `kubectl apply -f k8s/rabbitmq-deployment.yaml`
  - [ ] PostgreSQL deployed: `kubectl apply -f k8s/postgres-deployment.yaml`
  - [ ] Neo4j deployed: `kubectl apply -f k8s/neo4j-deployment.yaml`
  - [ ] MinIO deployed: `kubectl apply -f k8s/minio-deployment.yaml`
  - [ ] All pods ready: `kubectl wait --for=condition=ready pod -l app=rabbitmq -n title-chain --timeout=300s`

- [ ] **Application Deployed**
  - [ ] OCR agent deployed: `kubectl apply -f k8s/ocr-agent-deployment.yaml`
  - [ ] NLP agent deployed: `kubectl apply -f k8s/nlp-agent-deployment.yaml`
  - [ ] API deployed: `kubectl apply -f k8s/api-deployment.yaml`
  - [ ] All deployments available: `kubectl wait --for=condition=available deployment/title-chain-api -n title-chain --timeout=300s`

- [ ] **Ingress Configured**
  - [ ] Ingress deployed: `kubectl apply -f k8s/ingress.yaml`
  - [ ] DNS records point to ingress
  - [ ] SSL certificates configured

### Initialization Phase

- [ ] **Databases Initialized**
  - [ ] API pod identified: `kubectl get pod -n title-chain -l app=title-chain-api`
  - [ ] PostgreSQL migrations run: `kubectl exec -n title-chain $API_POD -- alembic upgrade head`
  - [ ] Neo4j schema initialized: `kubectl exec -n title-chain $API_POD -- python scripts/init_neo4j.py`
  - [ ] MinIO bucket created: `kubectl exec -n title-chain $API_POD -- python scripts/init_databases.py`

### Verification Phase

- [ ] **Cluster Status Verified**
  - [ ] All pods running: `kubectl get pods -n title-chain`
  - [ ] All services created: `kubectl get svc -n title-chain`
  - [ ] PVCs bound: `kubectl get pvc -n title-chain`
  - [ ] No pod restarts: Check restart count in `kubectl get pods`

- [ ] **Application Verified**
  - [ ] API health check: `kubectl port-forward -n title-chain svc/title-chain-api-service 8000:8000` then `curl http://localhost:8000/health`
  - [ ] Logs clean: `kubectl logs -n title-chain -l app=title-chain-api --tail=100`
  - [ ] No error events: `kubectl get events -n title-chain --sort-by='.lastTimestamp'`

## Post-Deployment Checklist

### Monitoring Setup

- [ ] **Health Monitoring Configured**
  - [ ] Health check endpoints monitored
  - [ ] Uptime monitoring configured
  - [ ] Alert rules created
  - [ ] Notification channels configured

- [ ] **Performance Monitoring Configured**
  - [ ] Resource utilization monitored (CPU, memory, disk)
  - [ ] Processing time metrics collected
  - [ ] Queue depth monitored
  - [ ] Database performance monitored

- [ ] **Logging Configured**
  - [ ] Log aggregation configured
  - [ ] Log retention policy set
  - [ ] Log rotation configured
  - [ ] Error alerting configured

### Backup Configuration

- [ ] **Backup Strategy Implemented**
  - [ ] PostgreSQL backup scheduled (daily)
  - [ ] Neo4j backup scheduled (daily)
  - [ ] MinIO backup/replication configured
  - [ ] Backup retention policy set (30 days)
  - [ ] Backup verification scheduled (weekly)

- [ ] **Backup Testing**
  - [ ] Test restore performed
  - [ ] Restore procedure documented
  - [ ] Recovery time tested
  - [ ] Backup integrity verified

### Security Hardening

- [ ] **Security Measures Implemented**
  - [ ] Firewall rules active
  - [ ] Network policies configured (Kubernetes)
  - [ ] SSL/TLS enabled for external connections
  - [ ] Rate limiting configured
  - [ ] Intrusion detection configured

- [ ] **Access Control Configured**
  - [ ] User accounts created
  - [ ] Roles and permissions assigned
  - [ ] API authentication enabled
  - [ ] Audit logging enabled

### Documentation

- [ ] **Operational Documentation Complete**
  - [ ] Deployment details documented
  - [ ] Configuration documented
  - [ ] Credentials stored securely
  - [ ] Runbooks created
  - [ ] Contact information updated

- [ ] **Team Training**
  - [ ] Operations team trained
  - [ ] Incident response procedures reviewed
  - [ ] Escalation paths defined
  - [ ] On-call schedule established

## Performance Validation Checklist

### Performance Requirements (Requirements 10.1, 10.2)

- [ ] **Small File Processing (<50 documents)**
  - [ ] Test with 10 documents: Processing time < 10 minutes
  - [ ] Test with 25 documents: Processing time < 10 minutes
  - [ ] Test with 50 documents: Processing time < 10 minutes
  - [ ] Average processing time meets requirement

- [ ] **Large File Processing (50-200 documents)**
  - [ ] Test with 75 documents: Processing time < 30 minutes
  - [ ] Test with 100 documents: Processing time < 30 minutes
  - [ ] Test with 150 documents: Processing time < 30 minutes
  - [ ] Test with 200 documents: Processing time < 30 minutes
  - [ ] Average processing time meets requirement

- [ ] **Parallel Processing (Requirement 10.3)**
  - [ ] Multiple documents processed concurrently
  - [ ] Worker pool functioning correctly
  - [ ] No resource contention issues

- [ ] **Progress Tracking (Requirement 10.4)**
  - [ ] Progress updates at 25% completion
  - [ ] Progress updates at 50% completion
  - [ ] Progress updates at 75% completion
  - [ ] Progress updates at 100% completion

### Load Testing

- [ ] **Concurrent Users**
  - [ ] 10 concurrent users: System stable
  - [ ] 50 concurrent users: System stable
  - [ ] 100 concurrent users: System stable
  - [ ] Response times acceptable under load

- [ ] **Queue Processing**
  - [ ] Queue depth remains manageable
  - [ ] No message backlog building up
  - [ ] Agents processing at expected rate

## Functional Validation Checklist

### Document Ingestion (Requirement 1)

- [ ] **Document Upload**
  - [ ] PDF documents upload successfully
  - [ ] Scanned documents upload successfully
  - [ ] Handwritten documents upload successfully
  - [ ] Document metadata extracted correctly
  - [ ] Failed uploads create missing document entries

### OCR Processing (Requirement 1.1)

- [ ] **Text Extraction**
  - [ ] Machine-printed text extracted with >95% accuracy
  - [ ] Handwritten text routed to specialized OCR
  - [ ] Confidence scores calculated correctly
  - [ ] OCR results stored in database

### Entity Extraction (Requirements 3.1-3.5)

- [ ] **Legal Entities Extracted**
  - [ ] Grantor/grantee names extracted from deeds
  - [ ] Borrower/lender names extracted from mortgages
  - [ ] Creditor/debtor names extracted from liens
  - [ ] Dates normalized to ISO 8601 format
  - [ ] Confidence scores assigned correctly

### Title Chain Generation (Requirements 4.1-4.5)

- [ ] **Title Chain Created**
  - [ ] Chronological ordering correct
  - [ ] Ownership transfers included
  - [ ] Encumbrances included
  - [ ] Duplicate transactions consolidated
  - [ ] JSON and HTML formats generated

### Alert Generation (Requirements 5.1-5.5)

- [ ] **Alerts Created**
  - [ ] Break-in-chain alerts generated
  - [ ] Gap alerts generated (>90 days)
  - [ ] Unreleased encumbrance alerts generated
  - [ ] Probate transfer alerts generated
  - [ ] Alert severity levels correct

### Risk Scoring (Requirements 8.1-8.6)

- [ ] **Risk Scores Calculated**
  - [ ] Break-in-chain score (30% weight)
  - [ ] Missing documents score (25% weight)
  - [ ] Unresolved encumbrances score (25% weight)
  - [ ] Rule violations score (20% weight)
  - [ ] Overall risk score (0-100)
  - [ ] Risk level classification correct
  - [ ] Senior review flag set when score >70

## Production Readiness Checklist

### Final Verification

- [ ] **All Systems Operational**
  - [ ] All services running
  - [ ] All health checks passing
  - [ ] No errors in logs
  - [ ] Performance requirements met
  - [ ] Functional requirements met

- [ ] **Monitoring Active**
  - [ ] Dashboards accessible
  - [ ] Alerts configured and tested
  - [ ] On-call rotation active
  - [ ] Incident response ready

- [ ] **Backups Verified**
  - [ ] Automated backups running
  - [ ] Backup integrity verified
  - [ ] Restore procedure tested
  - [ ] Disaster recovery plan documented

- [ ] **Security Validated**
  - [ ] Security scan completed
  - [ ] Vulnerabilities addressed
  - [ ] Access controls verified
  - [ ] Compliance requirements met

### Go-Live Approval

- [ ] **Stakeholder Sign-Off**
  - [ ] Technical lead approval
  - [ ] Operations team approval
  - [ ] Security team approval
  - [ ] Management approval

- [ ] **Communication**
  - [ ] Users notified of go-live
  - [ ] Support team briefed
  - [ ] Documentation published
  - [ ] Feedback channels established

## Post-Go-Live Checklist

### First 24 Hours

- [ ] **Continuous Monitoring**
  - [ ] Monitor system health every hour
  - [ ] Review logs for errors
  - [ ] Check performance metrics
  - [ ] Verify backup completion

- [ ] **User Feedback**
  - [ ] Collect initial user feedback
  - [ ] Address critical issues immediately
  - [ ] Document any problems
  - [ ] Update runbooks as needed

### First Week

- [ ] **Performance Review**
  - [ ] Analyze processing times
  - [ ] Review resource utilization
  - [ ] Identify optimization opportunities
  - [ ] Adjust scaling if needed

- [ ] **Stability Assessment**
  - [ ] Review error rates
  - [ ] Check for memory leaks
  - [ ] Verify backup integrity
  - [ ] Assess capacity needs

### First Month

- [ ] **Optimization**
  - [ ] Implement performance improvements
  - [ ] Tune resource allocations
  - [ ] Optimize database queries
  - [ ] Update documentation

- [ ] **Review and Planning**
  - [ ] Conduct post-deployment review
  - [ ] Document lessons learned
  - [ ] Plan future improvements
  - [ ] Update procedures

## Rollback Checklist

If issues arise and rollback is needed:

- [ ] **Rollback Decision Made**
  - [ ] Issue severity assessed
  - [ ] Rollback approved by stakeholders
  - [ ] Users notified

- [ ] **Rollback Executed**
  - [ ] Previous version deployed
  - [ ] Database restored (if needed)
  - [ ] Services verified
  - [ ] Users notified of completion

- [ ] **Post-Rollback**
  - [ ] Root cause identified
  - [ ] Fix developed and tested
  - [ ] Redeployment planned
  - [ ] Incident documented

---

**Document Version**: 1.0.0  
**Last Updated**: 2024  
**Maintained By**: Title Chain Development Team
