# DEPLOYMENT_CHECKLIST.md - Production Readiness

## Pre-Deployment Checklist

### Security
- [ ] Set `DEBUG=False` in `.env`
- [ ] Use strong PostgreSQL password (min 20 chars)
- [ ] Enable HTTPS in reverse proxy (nginx/Caddy)
- [ ] Rotate API keys regularly
- [ ] Set up firewall rules (only allow 80/443)
- [ ] Enable database encryption at rest
- [ ] Backup API keys in secure vault (1Password, Vault, etc.)

### Performance
- [ ] Configure `PDF_CHUNK_SIZE` based on budget (default 10)
- [ ] Set up database indexing
- [ ] Enable query caching (future: Redis)
- [ ] Configure database connection pooling
- [ ] Load test with sample PDFs

### Database
- [ ] Initialize PostgreSQL 14+
- [ ] Install pgvector extension
- [ ] Run migrations: `alembic upgrade head`
- [ ] Set up backup strategy
- [ ] Test disaster recovery
- [ ] Configure replication (if HA needed)

### Monitoring
- [ ] Set up error logging (Sentry/Datadog)
- [ ] Configure performance monitoring
- [ ] Set up alerts for failures
- [ ] Create dashboards for key metrics
- [ ] Implement log aggregation (ELK/Splunk)

### Docker/Deployment
- [ ] Build Docker image: `docker build -t pdf-processor:vX.X.X .`
- [ ] Push to registry (Docker Hub/ECR/GCR)
- [ ] Test image locally
- [ ] Set up CI/CD pipeline (GitHub Actions/GitLab CI)
- [ ] Configure environment for production
- [ ] Set up secrets management

### Testing
- [ ] Unit tests for services
- [ ] Integration tests for API
- [ ] Load test PDF processor
- [ ] Stress test database
- [ ] Test API with various PDF types
- [ ] Test error scenarios

### Documentation
- [ ] Update API docs with production endpoints
- [ ] Document deployment architecture
- [ ] Create runbooks for common issues
- [ ] Document scaling procedures
- [ ] Create incident response procedures

### Compliance
- [ ] GDPR compliance (if EU users)
- [ ] Data retention policy
- [ ] Privacy policy updated
- [ ] Terms of service updated
- [ ] Audit logging enabled

---

## Deployment Commands

### Local Development
```bash
docker-compose up -d
docker-compose logs -f api
docker-compose down
```

### Production (Single Server)
```bash
# Build and run
docker pull pdf-processor:latest
docker run -d \
  --name pdf-processor \
  --restart always \
  -p 8000:8000 \
  -e GEMINI_API_KEY=$GEMINI_API_KEY \
  -e DATABASE_URL=$DATABASE_URL \
  -e DEBUG=False \
  pdf-processor:latest
```

### Production (with Nginx Reverse Proxy)
```nginx
server {
    listen 443 ssl http2;
    server_name api.example.com;
    
    ssl_certificate /etc/ssl/certs/cert.pem;
    ssl_certificate_key /etc/ssl/private/key.pem;
    
    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Allow large PDF uploads
        client_max_body_size 500M;
    }
}
```

### Kubernetes Deployment
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: pdf-processor
spec:
  replicas: 3
  selector:
    matchLabels:
      app: pdf-processor
  template:
    metadata:
      labels:
        app: pdf-processor
    spec:
      containers:
      - name: api
        image: pdf-processor:latest
        ports:
        - containerPort: 8000
        env:
        - name: GEMINI_API_KEY
          valueFrom:
            secretKeyRef:
              name: pdf-processor-secrets
              key: gemini-api-key
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: pdf-processor-secrets
              key: database-url
        - name: DEBUG
          value: "False"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 5
```

---

## Monitoring Setup

### Prometheus Metrics
```python
# Add to app/main.py
from prometheus_client import Counter, Histogram, generate_latest

pdf_processed = Counter('pdfs_processed_total', 'Total PDFs processed')
questions_extracted = Counter('questions_extracted_total', 'Total questions extracted')
processing_time = Histogram('pdf_processing_seconds', 'Time to process PDF')

@app.get("/metrics")
async def metrics():
    return generate_latest()
```

### Sentry Setup
```python
# Add to app/main.py
import sentry_sdk

sentry_sdk.init(
    dsn=settings.sentry_dsn,
    traces_sample_rate=0.1,
)
```

### Health Check Endpoints
```bash
curl http://api.example.com/health
curl http://api.example.com/api/v1/statistics
```

---

## Scaling Strategy

### Phase 1: Single Instance (10-100 PDFs/day)
- Docker on single server
- PostgreSQL local or managed service
- Monitor metrics

### Phase 2: Multiple Instances (100-1000 PDFs/day)
- Load balancer (nginx/HAProxy)
- Managed PostgreSQL (RDS/Supabase)
- Message queue (Redis) for async tasks

### Phase 3: Distributed (1000+ PDFs/day)
- Kubernetes cluster
- Database replication
- Caching layer (Redis)
- CDN for static content
- Auto-scaling based on load

---

## Backup & Recovery

### Database Backup
```bash
# Daily backup to S3
pg_dump pdf_processor | gzip | aws s3 cp - s3://backups/pdf_processor_$(date +%Y%m%d).sql.gz

# Restore from backup
aws s3 cp s3://backups/pdf_processor_20240115.sql.gz - | gunzip | psql pdf_processor
```

### Disaster Recovery Plan
1. Backup all PDFs to cold storage
2. Database backups to S3/Cloud
3. API code in Git (GitHub/GitLab)
4. Configuration in secrets manager
5. Recovery time objective (RTO): 4 hours
6. Recovery point objective (RPO): 1 hour

---

## Rollback Procedure

If new version has issues:

```bash
# Rollback to previous Docker image
docker pull pdf-processor:v1.0.0
docker stop pdf-processor
docker run -d \
  --name pdf-processor \
  ... # same environment variables
  pdf-processor:v1.0.0

# Database schema rollback (if migration failed)
alembic downgrade -1
```

---

## Performance Tuning for Production

### PostgreSQL Optimization
```sql
-- Connection pooling
SET max_connections = 200;
SET shared_buffers = '4GB';
SET work_mem = '20MB';
SET maintenance_work_mem = '1GB';

-- Index on frequently searched fields
CREATE INDEX CONCURRENTLY idx_questions_topic_idx ON questions(topic);
CREATE INDEX CONCURRENTLY idx_questions_created_idx ON questions(created_at DESC);
```

### API Optimization
```python
# Add caching
from functools import lru_cache

@lru_cache(maxsize=1000)
def get_topic_cache(topic):
    # This will cache 1000 most recent topic queries
    pass
```

### PDF Processing Optimization
```python
# Increase batch size for faster processing
PDF_CHUNK_SIZE = 20  # Process 20 pages in parallel

# Increase workers
max_workers = 8
```

---

## Cost Optimization

### Gemini API Costs
- Flash: ~$0.075 per 1M input tokens
- Estimate: $0.10-0.30 per 100-page PDF
- **Cost per question: ~$0.0015**

### Optimization Strategies
1. Reduce `PDF_CHUNK_SIZE` (slower but cheaper)
2. Combine questions per API call
3. Cache results for duplicate PDFs
4. Use cheaper models when available

### Example: 1000 PDFs/month
- Average PDF: 100 pages
- Gemini cost: 1000 × $0.25 = $250/month
- Database cost: $50-200/month (depends on managed service)
- **Total: $300-450/month for 100K+ questions**

---

## Incident Response

### PDF Processing Failed
```
1. Check logs: docker-compose logs api
2. Verify Gemini API key is valid
3. Check PostgreSQL connection
4. Retry processing: POST /api/v1/process-pdf
5. If persists, escalate
```

### Database Connection Lost
```
1. Verify PostgreSQL is running
2. Check network connectivity
3. Verify credentials in .env
4. Restart API container
5. If not resolved, failover to replica
```

### High Error Rate
```
1. Check API logs for patterns
2. Monitor Gemini API status
3. Check database performance
4. Check free disk space
5. Scale up if needed
```

---

## Success Metrics

Monitor these in production:

| Metric | Target | Action if Failed |
|--------|--------|------------------|
| API latency | <100ms | Scale up |
| Processing latency | <1 sec per page | Increase batch size |
| Error rate | <0.1% | Investigate logs |
| Database latency | <50ms | Optimize queries |
| Uptime | >99.9% | Review SLA |
| Cost per question | <$0.01 | Optimize batching |

---

Ready for production! 🚀
