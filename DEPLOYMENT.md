# Deployment Guide - Open Source Mentor Bot

## Overview

This guide covers deploying the Open Source Mentor Bot webpage with file vectorization functionality to various environments.

## Environment Setup

### 1. Local Development

**Prerequisites:**
- Python 3.11+
- pip/venv
- A code editor

**Setup:**

```bash
# Clone repository
git clone <repo-url>
cd mentor-bot

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your settings

# Run server
python server.py
```

Access: `http://localhost:8000`

### 2. Docker Container (Single Machine)

**Prerequisites:**
- Docker or Podman installed
- Docker Compose

**Deployment:**

```bash
# Build image
podman build -t mentor-bot:latest .

# Run with compose
podman-compose up -d

# View logs
podman-compose logs -f mentor-bot

# Stop
podman-compose down
```

Access: `http://localhost:8000`

### 3. Traefik + Multiple Teams (Hackathon Setup)

**Prerequisites:**
- Traefik reverse proxy running
- Shared registry
- Multiple team directories

**Setup:**

```bash
# Create team directory
mkdir -p /srv/containers/team1
cd /srv/containers/team1

# Copy application files
cp -r /path/to/mentor-bot/* .

# Create .env file
cat > .env << EOF
TEAM_SUBDOMAIN=team1
HOST_SUFFIX=192.168.1.100.sslip.io
LITEMAAS_BASE_URL=http://litemaas:8000
LITEMAAS_API_KEY=${TEAM1_API_KEY}
REGISTRY_HOST=registry.192.168.1.100.sslip.io
REGISTRY_NAMESPACE=team1
IMAGE_NAME=mentor-bot
TAG=latest
EOF

# Build and push to registry
podman login registry.192.168.1.100.sslip.io
podman build -t registry.192.168.1.100.sslip.io/team1/mentor-bot:latest .
podman push registry.192.168.1.100.sslip.io/team1/mentor-bot:latest

# Deploy with compose
podman-compose up -d
```

Access: `http://team1.192.168.1.100.sslip.io`

### 4. OpenShift (Production)

**Prerequisites:**
- OpenShift cluster access
- oc CLI
- Project created

**Deployment:**

```bash
# Login to OpenShift
oc login <cluster-url>

# Create project
oc new-project mentor-bot-team1

# Create ConfigMap for environment
oc create configmap mentor-bot-config \
  --from-literal=LITEMAAS_BASE_URL=http://litemaas:8000 \
  --from-literal=LITEMAAS_MODEL=Llama-4-Scout-17B

# Create Secret for API key
oc create secret generic mentor-bot-secret \
  --from-literal=LITEMAAS_API_KEY=<api-key>

# Deploy image stream and deployment
oc new-app --name=mentor-bot \
  --image=registry.redhat.io/team1/mentor-bot:latest \
  -e LITEMAAS_BASE_URL=http://litemaas:8000

# Expose service
oc expose svc/mentor-bot --hostname=mentor-bot-team1.apps.cluster.com

# Monitor deployment
oc rollout status deployment/mentor-bot
oc logs -f deployment/mentor-bot
```

## LiteMAAS Integration

### Configuration

The application connects to LiteMAAS for:
- **LLM Inference**: Generate responses
- **Embeddings**: Create document vectors
- **Model Selection**: Switch between models

### Environment Variables

```bash
LITEMAAS_BASE_URL=http://litemaas:8000
LITEMAAS_API_KEY=your-api-key-here
LITEMAAS_MODEL=Llama-4-Scout-17B
```

### Testing Connection

```bash
# Test API connectivity
curl -H "Authorization: Bearer ${LITEMAAS_API_KEY}" \
  ${LITEMAAS_BASE_URL}/v1/models

# Test inference
curl -X POST ${LITEMAAS_BASE_URL}/v1/chat/completions \
  -H "Authorization: Bearer ${LITEMAAS_API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Llama-4-Scout-17B",
    "messages": [{"role": "user", "content": "Hello"}]
  }'
```

## File Storage

### Development

Uses temporary directory:
```bash
UPLOAD_DIR=/tmp/mentor_bot_uploads
```

### Production

Recommendations:
- Use persistent volume (Docker)
- Use PersistentVolumeClaim (Kubernetes)
- Back up uploads to object storage

**Example (Kubernetes):**

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: mentor-uploads
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 50Gi
```

## Database Considerations

### Current (In-Memory)

- ✓ Simple, no setup required
- ✗ Data lost on restart
- ✗ Not scalable
- ✗ No persistence

### Recommended (Production)

**Option 1: Vector Database (Weaviate)**

```yaml
version: '3.8'
services:
  weaviate:
    image: semitechnologies/weaviate:latest
    ports:
      - "8080:8080"
    environment:
      QUERY_DEFAULTS_LIMIT: 25
      AUTHENTICATION_APIKEY_ENABLED: true
      AUTHENTICATION_APIKEY_ALLOWED_KEYS: demo-key
```

**Option 2: PostgreSQL + pgvector**

```sql
CREATE EXTENSION vector;

CREATE TABLE documents (
    id SERIAL PRIMARY KEY,
    file_id VARCHAR(255),
    filename VARCHAR(255),
    content TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE chunks (
    id SERIAL PRIMARY KEY,
    document_id INTEGER REFERENCES documents(id),
    chunk_index INTEGER,
    text TEXT,
    embedding vector(384),
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX ON chunks USING ivfflat (embedding vector_cosine_ops);
```

## Monitoring & Logging

### Health Checks

```bash
# Application health
curl http://localhost:8000/health

# Stats endpoint
curl http://localhost:8000/api/stats
```

### Logging

Logs are printed to stdout/stderr:

```bash
# View logs (Docker)
podman logs -f mentor-bot

# View logs (Kubernetes)
oc logs -f deployment/mentor-bot
```

### Metrics

Add to monitoring (Prometheus/Grafana):
- Requests per second
- Vectorization time
- API response times
- Error rates

## Scaling Considerations

### Horizontal Scaling

1. **Stateless Design**: Application doesn't store user state
2. **Load Balancing**: Use Traefik or Kubernetes ingress
3. **Shared Storage**: Use PersistentVolume for uploads
4. **Cache Layers**: Add Redis for query caching

### Vertical Scaling

- Increase CPU: For vector operations
- Increase RAM: For larger document sets
- Increase Storage: For more uploads

### Performance Tips

- Limit chunk size for faster processing
- Cache embeddings in Redis
- Use batch processing for multiple files
- Implement request rate limiting
- Compress old data

## Security Hardening

### Before Production

- [ ] Enable authentication
- [ ] Add HTTPS/TLS
- [ ] Implement API key rotation
- [ ] Add input validation
- [ ] Use read-only containers
- [ ] Set resource limits
- [ ] Enable network policies
- [ ] Audit file access
- [ ] Sanitize LLM outputs
- [ ] Add Web Application Firewall

### Example Security Hardening

```dockerfile
# Run as non-root user
USER 1000

# Make filesystem read-only
RUN chmod -R 755 /app

# Set resource limits
RESOURCE_LIMITS:
  requests:
    memory: "256Mi"
    cpu: "250m"
  limits:
    memory: "512Mi"
    cpu: "500m"
```

## Backup & Recovery

### Backup Strategy

```bash
# Backup uploaded files
tar -czf mentor_bot_backup_$(date +%Y%m%d).tar.gz \
  /tmp/mentor_bot_uploads/

# Upload to S3/GCS
aws s3 cp mentor_bot_backup_*.tar.gz s3://backups/
```

### Recovery

```bash
# Restore from backup
tar -xzf mentor_bot_backup_20240101.tar.gz -C /
```

## Troubleshooting

### Port Already in Use

```bash
# Find process using port
lsof -i :8000

# Kill process
kill -9 <PID>
```

### Container Won't Start

```bash
# Check logs
podman logs mentor-bot

# Inspect image
podman inspect mentor-bot:latest

# Check environment
podman run -it mentor-bot:latest env | grep LITEMAAS
```

### Connection Issues

```bash
# Test LiteMAAS connectivity
curl -v ${LITEMAAS_BASE_URL}/health

# Check DNS
nslookup litemaas

# Test from container
podman run --network host mentor-bot:latest \
  curl -v http://litemaas:8000/health
```

## Maintenance

### Regular Tasks

- Monitor disk usage
- Rotate logs
- Update dependencies
- Verify backups
- Test recovery procedures
- Review security settings
- Monitor API usage

### Updates

```bash
# Update base image
podman pull python:3.11-slim

# Rebuild application
podman build --no-cache -t mentor-bot:latest .

# Test before deploying
podman-compose up -d
# Test functionality...

# Deploy to production
podman push mentor-bot:latest
podman-compose -f compose.prod.yaml up -d
```

## Support Resources

- Application README: See README.md
- LiteMAAS Docs: https://github.com/
- Traefik Docs: https://doc.traefik.io
- OpenShift Docs: https://docs.openshift.com
- Podman Docs: https://docs.podman.io

## Next Steps

1. Review security checklist before production
2. Set up monitoring and alerting
3. Implement backup procedures
4. Document your deployment
5. Train team on operation
6. Plan for scaling needs
