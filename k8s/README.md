# Kubernetes Deployment Manifests

This directory contains Kubernetes manifests for deploying the Title Chain Automation System.

## Directory Structure

```
k8s/
├── namespace.yaml              # Namespace definition
├── configmap.yaml              # Application configuration
├── secrets.yaml                # Sensitive credentials (template)
├── api-deployment.yaml         # API service deployment
├── ocr-agent-deployment.yaml   # OCR agent deployment
├── nlp-agent-deployment.yaml   # Legal NLP agent deployment
├── rabbitmq-deployment.yaml    # RabbitMQ message queue
├── postgres-deployment.yaml    # PostgreSQL database
├── neo4j-deployment.yaml       # Neo4j graph database
├── minio-deployment.yaml       # MinIO object storage
└── ingress.yaml                # Ingress configuration
```

## Prerequisites

- Kubernetes cluster 1.27+
- kubectl CLI configured
- Container images pushed to registry
- Storage provisioner configured
- Ingress controller installed (nginx recommended)

## Quick Start

### 1. Update Configuration

Edit `secrets.yaml` and replace all `CHANGE_ME_IN_PRODUCTION` values:

```bash
# Generate strong passwords
openssl rand -base64 32
```

Update image references in deployment files to point to your container registry.

### 2. Deploy Infrastructure

```bash
# Create namespace
kubectl apply -f namespace.yaml

# Create configuration
kubectl apply -f configmap.yaml
kubectl apply -f secrets.yaml

# Deploy infrastructure services
kubectl apply -f rabbitmq-deployment.yaml
kubectl apply -f postgres-deployment.yaml
kubectl apply -f neo4j-deployment.yaml
kubectl apply -f minio-deployment.yaml

# Wait for services to be ready
kubectl wait --for=condition=ready pod -l app=rabbitmq -n title-chain --timeout=300s
kubectl wait --for=condition=ready pod -l app=postgres -n title-chain --timeout=300s
kubectl wait --for=condition=ready pod -l app=neo4j -n title-chain --timeout=300s
kubectl wait --for=condition=ready pod -l app=minio -n title-chain --timeout=300s
```

### 3. Deploy Application

```bash
# Deploy agents and API
kubectl apply -f ocr-agent-deployment.yaml
kubectl apply -f nlp-agent-deployment.yaml
kubectl apply -f api-deployment.yaml

# Wait for deployments
kubectl wait --for=condition=available deployment/title-chain-api -n title-chain --timeout=300s
```

### 4. Configure Ingress

Update `ingress.yaml` with your domain and apply:

```bash
kubectl apply -f ingress.yaml
```

### 5. Initialize Databases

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

## Resource Requirements

### Minimum Cluster Resources

- **Nodes**: 3 worker nodes
- **CPU**: 12 cores total
- **Memory**: 32GB total
- **Storage**: 300GB persistent storage

### Per-Service Resources

| Service | CPU Request | CPU Limit | Memory Request | Memory Limit | Storage |
|---------|-------------|-----------|----------------|--------------|---------|
| API | 250m | 1000m | 512Mi | 1Gi | - |
| OCR Agent | 500m | 2000m | 1Gi | 2Gi | - |
| NLP Agent | 500m | 2000m | 2Gi | 4Gi | - |
| RabbitMQ | 250m | 1000m | 512Mi | 1Gi | 10Gi |
| PostgreSQL | 500m | 2000m | 1Gi | 2Gi | 50Gi |
| Neo4j | 500m | 2000m | 2Gi | 4Gi | 60Gi |
| MinIO | 250m | 1000m | 512Mi | 2Gi | 100Gi |

## Scaling

### Manual Scaling

```bash
# Scale API
kubectl scale deployment title-chain-api -n title-chain --replicas=5

# Scale OCR agents
kubectl scale deployment title-chain-ocr-agent -n title-chain --replicas=4

# Scale NLP agents
kubectl scale deployment title-chain-nlp-agent -n title-chain --replicas=3
```

### Auto-Scaling

Horizontal Pod Autoscalers (HPA) are configured for:
- API: 3-10 replicas (CPU: 70%, Memory: 80%)
- OCR Agent: 2-8 replicas (CPU: 75%, Memory: 80%)
- NLP Agent: 2-6 replicas (CPU: 75%, Memory: 80%)

Monitor HPA status:
```bash
kubectl get hpa -n title-chain
```

## Monitoring

### Check Status

```bash
# All resources
kubectl get all -n title-chain

# Pods
kubectl get pods -n title-chain

# Services
kubectl get svc -n title-chain

# Persistent volumes
kubectl get pvc -n title-chain
```

### View Logs

```bash
# API logs
kubectl logs -n title-chain -l app=title-chain-api --tail=100 -f

# OCR agent logs
kubectl logs -n title-chain -l app=title-chain-ocr-agent --tail=100 -f

# All logs
kubectl logs -n title-chain --all-containers=true --tail=100 -f
```

### Resource Usage

```bash
# Pod resource usage
kubectl top pods -n title-chain

# Node resource usage
kubectl top nodes
```

## Maintenance

### Rolling Updates

```bash
# Update API image
kubectl set image deployment/title-chain-api \
  api=your-registry/title-chain-api:1.1.0 \
  -n title-chain

# Monitor rollout
kubectl rollout status deployment/title-chain-api -n title-chain

# Check rollout history
kubectl rollout history deployment/title-chain-api -n title-chain
```

### Rollback

```bash
# Rollback to previous version
kubectl rollout undo deployment/title-chain-api -n title-chain

# Rollback to specific revision
kubectl rollout undo deployment/title-chain-api -n title-chain --to-revision=2
```

### Restart Services

```bash
# Restart all deployments
kubectl rollout restart deployment -n title-chain

# Restart specific deployment
kubectl rollout restart deployment/title-chain-api -n title-chain
```

## Backup and Recovery

### Database Backups

```bash
# PostgreSQL backup
kubectl exec -n title-chain $(kubectl get pod -n title-chain -l app=postgres -o jsonpath='{.items[0].metadata.name}') \
  -- pg_dump -U postgres title_chain > backup.sql

# Neo4j backup
kubectl exec -n title-chain $(kubectl get pod -n title-chain -l app=neo4j -o jsonpath='{.items[0].metadata.name}') \
  -- neo4j-admin database dump neo4j --to-path=/backups
```

### Persistent Volume Snapshots

If your storage provider supports snapshots:

```bash
# Create snapshot (example for AWS EBS)
kubectl create -f - <<EOF
apiVersion: snapshot.storage.k8s.io/v1
kind: VolumeSnapshot
metadata:
  name: postgres-snapshot
  namespace: title-chain
spec:
  volumeSnapshotClassName: ebs-csi-snapshot-class
  source:
    persistentVolumeClaimName: postgres-data-postgres-0
EOF
```

## Troubleshooting

### Pod Not Starting

```bash
# Describe pod
kubectl describe pod -n title-chain <pod-name>

# Check events
kubectl get events -n title-chain --sort-by='.lastTimestamp'

# Check logs
kubectl logs -n title-chain <pod-name>
```

### Service Not Accessible

```bash
# Check service endpoints
kubectl get endpoints -n title-chain

# Test service connectivity
kubectl run -it --rm debug --image=busybox --restart=Never -n title-chain -- sh
# Inside pod: wget -O- http://title-chain-api-service:8000/health
```

### Storage Issues

```bash
# Check PVC status
kubectl get pvc -n title-chain

# Check PV status
kubectl get pv

# Describe PVC
kubectl describe pvc -n title-chain <pvc-name>
```

### Resource Constraints

```bash
# Check resource usage
kubectl top pods -n title-chain

# Check resource limits
kubectl describe pod -n title-chain <pod-name> | grep -A 5 Limits

# Check node capacity
kubectl describe nodes | grep -A 5 "Allocated resources"
```

## Security

### Network Policies

Consider implementing network policies to restrict traffic:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: api-network-policy
  namespace: title-chain
spec:
  podSelector:
    matchLabels:
      app: title-chain-api
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: ingress-nginx
    ports:
    - protocol: TCP
      port: 8000
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: postgres
    ports:
    - protocol: TCP
      port: 5432
```

### Pod Security

All deployments use:
- Non-root user (UID 1000)
- Read-only root filesystem where possible
- Resource limits
- Health checks

### Secrets Management

For production, use external secret management:

```bash
# Example: Using External Secrets Operator with AWS Secrets Manager
kubectl apply -f - <<EOF
apiVersion: external-secrets.io/v1beta1
kind: SecretStore
metadata:
  name: aws-secrets-manager
  namespace: title-chain
spec:
  provider:
    aws:
      service: SecretsManager
      region: us-east-1
---
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: title-chain-secrets
  namespace: title-chain
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: aws-secrets-manager
    kind: SecretStore
  target:
    name: title-chain-secrets
  data:
  - secretKey: POSTGRES_PASSWORD
    remoteRef:
      key: title-chain/postgres-password
EOF
```

## Production Checklist

Before deploying to production:

- [ ] Update all secrets with strong passwords
- [ ] Configure persistent volume backups
- [ ] Set up monitoring and alerting
- [ ] Configure ingress with SSL/TLS
- [ ] Implement network policies
- [ ] Configure resource quotas
- [ ] Set up log aggregation
- [ ] Configure pod disruption budgets
- [ ] Test disaster recovery procedures
- [ ] Document runbooks

## Support

For issues or questions:
- Review [DEPLOYMENT.md](../docs/DEPLOYMENT.md)
- Check [TROUBLESHOOTING.md](../docs/TROUBLESHOOTING.md)
- Consult [OPERATIONS.md](../docs/OPERATIONS.md)

---

**Last Updated**: 2024  
**Maintained By**: Title Chain Development Team
