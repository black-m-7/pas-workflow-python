# Google Cloud Platform Setup Guide
## Task 1.6 - PAS Publication Workflow System

### 📋 Overview

This guide provides step-by-step instructions for setting up Google Cloud Platform infrastructure for the PAS (Philippine Agricultural Sciences) Publication Workflow System. This setup supports a production-ready Django application with PostgreSQL database, Redis caching, file storage, and CI/CD deployment.

### 🎯 Infrastructure Architecture

```
┌─────────────────────────────────────────────┐
│           Google Cloud Platform             │
├─────────────────────────────────────────────┤
│  🚀 Cloud Run (Django Application)         │
│  🗄️  Cloud SQL (PostgreSQL Database)       │
│  🗃️  Cloud Storage (File Storage)          │
│  ⚡ Memorystore (Redis Cache)              │
│  🔧 Cloud Build (CI/CD Pipeline)           │
│  📊 Cloud Monitoring (Logging & Metrics)   │
│  🤖 Vertex AI (ML Models)                  │
│  📝 Natural Language API (Text Analysis)   │
│  ⚙️  Cloud Tasks (Background Jobs)         │
│  📢 Pub/Sub (Event Messaging)              │
│  🔐 IAM (Security & Access Control)        │
└─────────────────────────────────────────────┘
```

### 📈 Cost Estimation (Monthly)

| Service | Configuration | Estimated Cost |
|---------|---------------|----------------|
| Cloud Run | 2-4 instances, 2GB RAM | $200-500 |
| Cloud SQL | db-standard-2, 100GB SSD | $300-600 |
| Cloud Storage | 1TB storage, 10GB egress | $50-150 |
| Memorystore | 1GB Redis instance | $100-200 |
| Cloud Build | 120 builds/month | $50-100 |
| Cloud Tasks | 1M task executions/month | $0-40 |
| Vertex AI | Training & prediction costs | $100-300 |
| Natural Language API | 100K document analysis/month | $100-200 |
| Pub/Sub | 1M messages/month | $0-40 |
| Monitoring & Logging | Standard tier | $50-100 |
| **Total Monthly Cost** | | **$950-2,230** |

---

## 🚀 Step-by-Step Setup Guide

### Prerequisites

- Google Cloud account with billing enabled
- `gcloud` CLI installed and configured
- Local development environment set up (Task 1.1 complete)
- Basic understanding of Google Cloud console

### Step 1: Create GCP Project and Enable APIs

#### 1.1 Create New Project

```bash
# Set project variables
export PROJECT_ID="pas-workflow-system"
export PROJECT_NAME="PAS Publication Workflow System"
export BILLING_ACCOUNT_ID="your-billing-account-id"

# Create project
gcloud projects create $PROJECT_ID --name="$PROJECT_NAME"

# Link billing account
gcloud billing projects link $PROJECT_ID --billing-account=$BILLING_ACCOUNT_ID

# Set as default project
gcloud config set project $PROJECT_ID
```

#### 1.2 Enable Required APIs

```bash
# Enable all required APIs at once
gcloud services enable \
  cloudbuild.googleapis.com \
  run.googleapis.com \
  sql-component.googleapis.com \
  sqladmin.googleapis.com \
  storage-component.googleapis.com \
  storage.googleapis.com \
  redis.googleapis.com \
  monitoring.googleapis.com \
  logging.googleapis.com \
  clouderrorreporting.googleapis.com \
  secretmanager.googleapis.com \
  compute.googleapis.com \
  vpcaccess.googleapis.com \
  servicenetworking.googleapis.com \
  cloudtasks.googleapis.com \
  pubsub.googleapis.com \
  aiplatform.googleapis.com \
  language.googleapis.com \
  containerregistry.googleapis.com
```

#### 1.3 Set Default Region and Zone

```bash
# Set to Asia-Pacific region (closest to Philippines)
gcloud config set compute/region asia-southeast1
gcloud config set compute/zone asia-southeast1-a
```

---

### Step 2: Set Up Cloud SQL PostgreSQL Instance

#### 2.1 Create Cloud SQL Instance

```bash
# Set database variables
export DB_INSTANCE_NAME="pas-workflow-db"
export DB_NAME="pas_workflow"
export DB_USER="pas_admin"
export DB_PASSWORD="$(openssl rand -base64 32)"

# Create PostgreSQL instance
gcloud sql instances create $DB_INSTANCE_NAME \
  --database-version=POSTGRES_15 \
  --tier=db-standard-2 \
  --region=asia-southeast1 \
  --storage-type=SSD \
  --storage-size=100GB \
  --storage-auto-increase \
  --backup-start-time=02:00 \
  --enable-bin-log \
  --maintenance-window-day=SUN \
  --maintenance-window-hour=03 \
  --deletion-protection

# Create database
gcloud sql databases create $DB_NAME --instance=$DB_INSTANCE_NAME

# Create database user
gcloud sql users create $DB_USER \
  --instance=$DB_INSTANCE_NAME \
  --password=$DB_PASSWORD

# Save database password to Secret Manager
echo -n "$DB_PASSWORD" | gcloud secrets create db-password --data-file=-
```

#### 2.2 Configure Database Connection

```bash
# Get connection name for Django settings
export CONNECTION_NAME=$(gcloud sql instances describe $DB_INSTANCE_NAME --format="value(connectionName)")

# Create database URL for Django
export DATABASE_URL="postgresql://$DB_USER:$DB_PASSWORD@/$DB_NAME?host=/cloudsql/$CONNECTION_NAME"

# Store in Secret Manager
echo -n "$DATABASE_URL" | gcloud secrets create database-url --data-file=-
```

#### 2.3 Enable Private IP (Recommended for Production)

```bash
# Create VPC peering for private IP
gcloud compute addresses create google-managed-services-default \
  --global \
  --purpose=VPC_PEERING \
  --prefix-length=16 \
  --network=projects/$PROJECT_ID/global/networks/default

# Create private connection
gcloud services vpc-peerings connect \
  --service=servicenetworking.googleapis.com \
  --ranges=google-managed-services-default \
  --network=default

# Update instance to use private IP
gcloud sql instances patch $DB_INSTANCE_NAME \
  --network=projects/$PROJECT_ID/global/networks/default \
  --no-assign-ip
```

---

### Step 3: Configure Cloud Storage Buckets

#### 3.1 Create Storage Buckets

```bash
# Set storage variables
export BUCKET_NAME="$PROJECT_ID-files"
export STATIC_BUCKET_NAME="$PROJECT_ID-static"
export BACKUP_BUCKET_NAME="$PROJECT_ID-backups"

# Create main file storage bucket
gsutil mb -p $PROJECT_ID -c STANDARD -l asia-southeast1 gs://$BUCKET_NAME

# Create static files bucket
gsutil mb -p $PROJECT_ID -c STANDARD -l asia-southeast1 gs://$STATIC_BUCKET_NAME

# Create backup bucket
gsutil mb -p $PROJECT_ID -c COLDLINE -l asia-southeast1 gs://$BACKUP_BUCKET_NAME
```

#### 3.2 Configure Bucket Policies

```bash
# Set lifecycle policy for main bucket (delete after 7 years)
cat > lifecycle-policy.json << EOF
{
  "lifecycle": {
    "rule": [
      {
        "action": {"type": "Delete"},
        "condition": {"age": 2555}
      },
      {
        "action": {"type": "SetStorageClass", "storageClass": "COLDLINE"},
        "condition": {"age": 365}
      }
    ]
  }
}
EOF

gsutil lifecycle set lifecycle-policy.json gs://$BUCKET_NAME

# Set CORS policy for file access
cat > cors-policy.json << EOF
[
  {
    "origin": ["https://$PROJECT_ID.appspot.com", "https://pas-journal.org"],
    "method": ["GET", "HEAD"],
    "maxAgeSeconds": 3600
  }
]
EOF

gsutil cors set cors-policy.json gs://$BUCKET_NAME

# Make static bucket publicly readable
gsutil iam ch allUsers:objectViewer gs://$STATIC_BUCKET_NAME
```

#### 3.3 Set Up File Security

```bash
# Create uniform bucket-level access
gsutil uniformbucketlevelaccess set on gs://$BUCKET_NAME

# Set default object ACL to private
gsutil defacl set private gs://$BUCKET_NAME

# Enable versioning for critical files
gsutil versioning set on gs://$BUCKET_NAME
```

---

### Step 4: Set Up Memorystore Redis Instance

#### 4.1 Create Redis Instance

```bash
# Set Redis variables
export REDIS_INSTANCE_NAME="pas-workflow-cache"
export REDIS_MEMORY_SIZE=1

# Create Redis instance
gcloud redis instances create $REDIS_INSTANCE_NAME \
  --size=$REDIS_MEMORY_SIZE \
  --region=asia-southeast1 \
  --redis-version=redis_6_x \
  --tier=standard \
  --connect-mode=PRIVATE_SERVICE_ACCESS
```

#### 4.2 Get Redis Connection Details

```bash
# Get Redis host and port
export REDIS_HOST=$(gcloud redis instances describe $REDIS_INSTANCE_NAME --region=asia-southeast1 --format="value(host)")
export REDIS_PORT=$(gcloud redis instances describe $REDIS_INSTANCE_NAME --region=asia-southeast1 --format="value(port)")

# Create Redis URL
export REDIS_URL="redis://$REDIS_HOST:$REDIS_PORT"

# Store in Secret Manager
echo -n "$REDIS_URL" | gcloud secrets create redis-url --data-file=-
```

---

### Step 5: Set Up Cloud Tasks for Background Processing

#### 5.1 Create Cloud Tasks Queues

```bash
# Set Cloud Tasks variables
export TASK_QUEUE_LOCATION="asia-southeast1"
export EMAIL_QUEUE_NAME="email-processing"
export FILE_QUEUE_NAME="file-processing"
export WORKFLOW_QUEUE_NAME="workflow-processing"

# Create email processing queue
gcloud tasks queues create $EMAIL_QUEUE_NAME \
  --location=$TASK_QUEUE_LOCATION \
  --max-concurrent-dispatches=100 \
  --max-dispatches-per-second=10

# Create file processing queue
gcloud tasks queues create $FILE_QUEUE_NAME \
  --location=$TASK_QUEUE_LOCATION \
  --max-concurrent-dispatches=50 \
  --max-dispatches-per-second=5

# Create workflow processing queue  
gcloud tasks queues create $WORKFLOW_QUEUE_NAME \
  --location=$TASK_QUEUE_LOCATION \
  --max-concurrent-dispatches=20 \
  --max-dispatches-per-second=2
```

#### 5.2 Configure Queue IAM Permissions

```bash
# Allow Cloud Run service to enqueue tasks
gcloud tasks queues add-iam-policy-binding $EMAIL_QUEUE_NAME \
  --location=$TASK_QUEUE_LOCATION \
  --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
  --role="roles/cloudtasks.enqueuer"

gcloud tasks queues add-iam-policy-binding $FILE_QUEUE_NAME \
  --location=$TASK_QUEUE_LOCATION \
  --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
  --role="roles/cloudtasks.enqueuer"

gcloud tasks queues add-iam-policy-binding $WORKFLOW_QUEUE_NAME \
  --location=$TASK_QUEUE_LOCATION \
  --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
  --role="roles/cloudtasks.enqueuer"
```

---

### Step 6: Set Up Pub/Sub for Event Messaging

#### 6.1 Create Pub/Sub Topics and Subscriptions

```bash
# Create topics for different event types
gcloud pubsub topics create manuscript-events
gcloud pubsub topics create review-events
gcloud pubsub topics create workflow-events
gcloud pubsub topics create notification-events

# Create subscriptions for processing services
gcloud pubsub subscriptions create manuscript-processor \
  --topic=manuscript-events \
  --ack-deadline=600

gcloud pubsub subscriptions create review-processor \
  --topic=review-events \
  --ack-deadline=300

gcloud pubsub subscriptions create workflow-processor \
  --topic=workflow-events \
  --ack-deadline=300

gcloud pubsub subscriptions create notification-processor \
  --topic=notification-events \
  --ack-deadline=60
```

#### 6.2 Configure Pub/Sub IAM Permissions

```bash
# Allow Cloud Run service to publish and subscribe
gcloud pubsub topics add-iam-policy-binding manuscript-events \
  --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
  --role="roles/pubsub.publisher"

gcloud pubsub subscriptions add-iam-policy-binding manuscript-processor \
  --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
  --role="roles/pubsub.subscriber"

# Repeat for other topics and subscriptions
for topic in review-events workflow-events notification-events; do
  gcloud pubsub topics add-iam-policy-binding $topic \
    --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
    --role="roles/pubsub.publisher"
done

for subscription in review-processor workflow-processor notification-processor; do
  gcloud pubsub subscriptions add-iam-policy-binding $subscription \
    --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
    --role="roles/pubsub.subscriber"
done
```

---

### Step 7: Configure Vertex AI for ML Models

#### 7.1 Create Vertex AI Resources

```bash
# Set Vertex AI variables
export VERTEX_AI_REGION="asia-southeast1"
export ML_MODEL_NAME="reviewer-matcher"
export DATASET_NAME="pas-manuscripts"

# Create AI dataset for manuscript-reviewer matching
gcloud ai datasets create \
  --region=$VERTEX_AI_REGION \
  --display-name=$DATASET_NAME \
  --metadata-schema-uri="gs://google-cloud-aiplatform/schema/dataset/metadata/text_1.0.0.yaml"

# Get dataset ID
export DATASET_ID=$(gcloud ai datasets list --region=$VERTEX_AI_REGION --filter="displayName:$DATASET_NAME" --format="value(name)" | cut -d'/' -f6)
```

#### 7.2 Set Up Model Training Environment

```bash
# Create training job configuration
cat > training-config.yaml << 'EOF'
displayName: "reviewer-matching-training"
trainingTaskDefinition: "gs://google-cloud-aiplatform/schema/trainingjob/definition/custom_task_1.0.0.yaml"
trainingTaskInputs:
  scaleTier: CUSTOM
  masterType: n1-standard-4
  workerCount: 0
  parameterServerCount: 0
  workerType: n1-standard-4
  parameterServerType: n1-standard-4
  packageUris:
    - "gs://your-bucket/training-package.tar.gz"
  pythonModule: "trainer.task"
  args:
    - "--model-dir"
    - "gs://your-bucket/model-output"
baseOutputDirectory:
  outputUriPrefix: "gs://your-bucket/training-output"
EOF

# Store training configuration
gsutil cp training-config.yaml gs://$BUCKET_NAME/ml-configs/
```

#### 7.3 Configure Natural Language API

```bash
# Create service account for NLP processing
gcloud iam service-accounts create pas-nlp-processor \
  --description="Service account for Natural Language API processing" \
  --display-name="PAS NLP Processor"

export NLP_SERVICE_ACCOUNT="pas-nlp-processor@$PROJECT_ID.iam.gserviceaccount.com"

# Grant necessary permissions
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$NLP_SERVICE_ACCOUNT" \
  --role="roles/language.serviceAgent"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
  --role="roles/ml.developer"

# Create and store API key for Natural Language API
gcloud iam service-accounts keys create nlp-key.json \
  --iam-account=$NLP_SERVICE_ACCOUNT

gcloud secrets create nlp-credentials --data-file=nlp-key.json
rm nlp-key.json
```

---

### Step 8: Configure IAM Roles and Service Accounts

#### 8.1 Create Service Accounts

```bash
# Create service account for Cloud Run
gcloud iam service-accounts create pas-workflow-app \
  --description="Service account for PAS Workflow Django application" \
  --display-name="PAS Workflow App"

# Create service account for Cloud Build
gcloud iam service-accounts create pas-workflow-build \
  --description="Service account for PAS Workflow CI/CD" \
  --display-name="PAS Workflow Build"

# Get service account emails
export APP_SERVICE_ACCOUNT="pas-workflow-app@$PROJECT_ID.iam.gserviceaccount.com"
export BUILD_SERVICE_ACCOUNT="pas-workflow-build@$PROJECT_ID.iam.gserviceaccount.com"
```

#### 8.2 Assign IAM Roles

```bash
# Cloud Run application permissions - Core Services
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
  --role="roles/cloudsql.client"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
  --role="roles/storage.objectAdmin"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
  --role="roles/redis.editor"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
  --role="roles/secretmanager.secretAccessor"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
  --role="roles/monitoring.writer"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
  --role="roles/logging.logWriter"

# Additional permissions for new services
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
  --role="roles/cloudtasks.enqueuer"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
  --role="roles/pubsub.publisher"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
  --role="roles/pubsub.subscriber"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
  --role="roles/ml.developer"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$APP_SERVICE_ACCOUNT" \
  --role="roles/language.serviceAgent"

# Cloud Build permissions
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$BUILD_SERVICE_ACCOUNT" \
  --role="roles/run.admin"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$BUILD_SERVICE_ACCOUNT" \
  --role="roles/storage.admin"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$BUILD_SERVICE_ACCOUNT" \
  --role="roles/iam.serviceAccountUser"
```

#### 8.3 Create Service Account Keys

```bash
# Create key for local development
gcloud iam service-accounts keys create credentials.json \
  --iam-account=$APP_SERVICE_ACCOUNT

# Store key content in Secret Manager
gcloud secrets create gcp-credentials --data-file=credentials.json

# Remove local key file for security
rm credentials.json
```

---

### Step 9: Set Up Cloud Run for Application Deployment

#### 9.1 Enable VPC Access Connector (for private resources)

```bash
# Create VPC Access connector for private Redis/SQL access
gcloud compute networks vpc-access connectors create pas-workflow-connector \
  --network default \
  --region asia-southeast1 \
  --range 10.8.0.0/28
```

#### 9.2 Create Cloud Run Service

```bash
# Deploy initial placeholder service
gcloud run deploy pas-workflow-app \
  --image gcr.io/cloudrun/hello \
  --region asia-southeast1 \
  --service-account $APP_SERVICE_ACCOUNT \
  --vpc-connector projects/$PROJECT_ID/locations/asia-southeast1/connectors/pas-workflow-connector \
  --add-cloudsql-instances $CONNECTION_NAME \
  --memory 2Gi \
  --cpu 2 \
  --concurrency 80 \
  --max-instances 10 \
  --set-env-vars "ENVIRONMENT=production" \
  --no-allow-unauthenticated

# Get service URL
export SERVICE_URL=$(gcloud run services describe pas-workflow-app --region asia-southeast1 --format "value(status.url)")
```

#### 9.3 Configure Custom Domain (Optional)

```bash
# Map custom domain to Cloud Run service
gcloud run domain-mappings create \
  --service pas-workflow-app \
  --domain pas-workflow.your-domain.com \
  --region asia-southeast1
```

---

### Step 10: Configure Cloud Build for CI/CD Pipeline

#### 10.1 Create Cloud Build Configuration

```yaml
# Save as cloudbuild.yaml in project root
steps:
  # Build the container image
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-t', 'gcr.io/$PROJECT_ID/pas-workflow:$COMMIT_SHA', '.']

  # Push the container image to Container Registry
  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', 'gcr.io/$PROJECT_ID/pas-workflow:$COMMIT_SHA']

  # Run database migrations
  - name: 'gcr.io/$PROJECT_ID/pas-workflow:$COMMIT_SHA'
    entrypoint: 'python'
    args: ['manage.py', 'migrate']
    env:
      - 'ENVIRONMENT=production'
    secretEnv: ['DATABASE_URL']

  # Collect static files
  - name: 'gcr.io/$PROJECT_ID/pas-workflow:$COMMIT_SHA'
    entrypoint: 'python'
    args: ['manage.py', 'collectstatic', '--noinput']
    env:
      - 'ENVIRONMENT=production'

  # Deploy to Cloud Run
  - name: 'gcr.io/cloud-builders/gcloud'
    args:
      - 'run'
      - 'deploy'
      - 'pas-workflow-app'
      - '--image=gcr.io/$PROJECT_ID/pas-workflow:$COMMIT_SHA'
      - '--region=asia-southeast1'
      - '--service-account=$_SERVICE_ACCOUNT'

availableSecrets:
  secretManager:
    - versionName: projects/$PROJECT_ID/secrets/database-url/versions/latest
      env: 'DATABASE_URL'

substitutions:
  _SERVICE_ACCOUNT: 'pas-workflow-app@${PROJECT_ID}.iam.gserviceaccount.com'

options:
  machineType: 'E2_HIGHCPU_8'
  logging: CLOUD_LOGGING_ONLY
```

#### 10.2 Connect to GitHub Repository

```bash
# Install Cloud Build app on your GitHub repository
# Then create trigger
gcloud builds triggers create github \
  --repo-name="pas-workflow-system" \
  --repo-owner="your-github-username" \
  --branch-pattern="^main$" \
  --build-config="cloudbuild.yaml" \
  --service-account="projects/$PROJECT_ID/serviceAccounts/$BUILD_SERVICE_ACCOUNT"
```

#### 10.3 Set Up Environment Variables

```bash
# Store all production environment variables in Secret Manager
echo -n "production" | gcloud secrets create django-environment --data-file=-
echo -n "your-secret-key-here" | gcloud secrets create django-secret-key --data-file=-
echo -n "your-postmark-token" | gcloud secrets create postmark-token --data-file=-
echo -n "$BUCKET_NAME" | gcloud secrets create storage-bucket --data-file=-
echo -n "your-sentry-dsn" | gcloud secrets create sentry-dsn --data-file=-
```

---

### Step 11: Set Up Basic Monitoring and Logging

#### 11.1 Create Custom Dashboards

```bash
# Create monitoring dashboard config
cat > dashboard-config.json << 'EOF'
{
  "displayName": "PAS Workflow System Dashboard",
  "mosaicLayout": {
    "tiles": [
      {
        "width": 6,
        "height": 4,
        "widget": {
          "title": "Cloud Run Request Count",
          "scorecard": {
            "gaugeView": {
              "lowerBound": 0,
              "upperBound": 1000
            },
            "timeSeriesQuery": {
              "timeSeriesFilter": {
                "filter": "resource.type=\"cloud_run_revision\"",
                "aggregation": {
                  "alignmentPeriod": "60s",
                  "perSeriesAligner": "ALIGN_RATE"
                }
              }
            }
          }
        }
      }
    ]
  }
}
EOF

# Create dashboard
gcloud monitoring dashboards create --config-from-file=dashboard-config.json
```

#### 11.2 Set Up Alerting Policies

```bash
# Create alerting policy for high error rate
cat > alert-policy.json << 'EOF'
{
  "displayName": "High Error Rate Alert",
  "conditions": [
    {
      "displayName": "Cloud Run Error Rate > 5%",
      "conditionThreshold": {
        "filter": "resource.type=\"cloud_run_revision\"",
        "comparison": "COMPARISON_GREATER_THAN",
        "thresholdValue": 0.05,
        "duration": "300s",
        "aggregations": [
          {
            "alignmentPeriod": "60s",
            "perSeriesAligner": "ALIGN_RATE"
          }
        ]
      }
    }
  ],
  "notificationChannels": ["projects/$PROJECT_ID/notificationChannels/YOUR_CHANNEL_ID"],
  "alertStrategy": {
    "autoClose": "1800s"
  }
}
EOF

# Create alert policy
gcloud alpha monitoring policies create --policy-from-file=alert-policy.json
```

#### 11.3 Configure Log-based Metrics

```bash
# Create log-based metric for application errors
gcloud logging metrics create django_errors \
  --description="Count of Django application errors" \
  --log-filter='resource.type="cloud_run_revision" AND severity>=ERROR'

# Create log-based metric for slow requests
gcloud logging metrics create slow_requests \
  --description="Count of slow requests (>2s)" \
  --log-filter='resource.type="cloud_run_revision" AND httpRequest.latency>"2s"'
```

---

## 🔐 Security Configuration

### Environment Variables Setup

Create a `.env.production` template:

```bash
# Production Environment Variables Template
ENVIRONMENT=production
DEBUG=False
SECRET_KEY=<stored-in-secret-manager>

# Database
DATABASE_URL=<stored-in-secret-manager>

# Redis
REDIS_URL=<stored-in-secret-manager>

# Google Cloud Storage
GCP_PROJECT_ID=$PROJECT_ID
GS_BUCKET_NAME=$BUCKET_NAME

# Email (Postmark)
POSTMARK_SERVER_TOKEN=<stored-in-secret-manager>

# Monitoring
SENTRY_DSN=<stored-in-secret-manager>

# Security
ALLOWED_HOSTS=["$SERVICE_URL", "pas-journal.org"]
CORS_ALLOWED_ORIGINS=["https://pas-journal.org"]
```

### Security Best Practices

1. **Enable Binary Authorization** for container security
2. **Use Private Google Access** for VPC networks
3. **Implement VPC Service Controls** for data exfiltration protection
4. **Enable Cloud Audit Logs** for all services
5. **Use Secret Manager** for all sensitive data
6. **Implement least privilege** IAM policies
7. **Enable Cloud Security Scanner** for vulnerability detection

---

## 📊 Monitoring and Maintenance

### Health Check Endpoints

Configure the following Django health check URLs for monitoring:

```python
# Add to Django urls.py
urlpatterns = [
    path('health/', HealthCheckView.as_view()),
    path('readiness/', ReadinessCheckView.as_view()),
    path('liveness/', LivenessCheckView.as_view()),
]
```

### Backup Strategy

```bash
# Set up automated database backups
gcloud sql backups create --instance=$DB_INSTANCE_NAME

# Schedule daily backups
gcloud scheduler jobs create http backup-database \
  --schedule="0 2 * * *" \
  --uri="https://sqladmin.googleapis.com/sql/v1beta4/projects/$PROJECT_ID/instances/$DB_INSTANCE_NAME/backupRuns" \
  --http-method=POST
```

### Performance Monitoring

Key metrics to monitor:
- **Cloud Run**: Request count, latency, error rate, memory usage
- **Cloud SQL**: Connection count, CPU utilization, disk usage
- **Redis**: Memory usage, hit rate, connection count
- **Storage**: Request count, bandwidth usage, error rate

---

## 🚀 Deployment Checklist

### Pre-Deployment Verification

- [ ] All APIs enabled and services running
- [ ] Database migrations tested
- [ ] Static files uploading correctly
- [ ] Environment variables configured
- [ ] Service accounts have correct permissions
- [ ] Monitoring and alerting configured
- [ ] Backup strategy implemented
- [ ] Security scanning completed
- [ ] Load testing performed
- [ ] Domain mapping configured (if applicable)

### Post-Deployment Testing

```bash
# Test application endpoints
curl -X GET $SERVICE_URL/health/
curl -X GET $SERVICE_URL/admin/
curl -X GET $SERVICE_URL/api/v1/status/

# Test database connectivity
gcloud sql connect $DB_INSTANCE_NAME --user=$DB_USER

# Test Redis connectivity
gcloud redis instances describe $REDIS_INSTANCE_NAME --region=asia-southeast1

# Verify file uploads work
# Upload test file via Django admin interface
```

---

## 💡 Troubleshooting Guide

### Common Issues and Solutions

#### Database Connection Issues
```bash
# Check Cloud SQL instance status
gcloud sql instances describe $DB_INSTANCE_NAME

# Verify VPC connector
gcloud compute networks vpc-access connectors describe pas-workflow-connector --region=asia-southeast1

# Check service account permissions
gcloud projects get-iam-policy $PROJECT_ID --flatten="bindings[].members" --format='table(bindings.role)' --filter="bindings.members:$APP_SERVICE_ACCOUNT"
```

#### Redis Connection Issues
```bash
# Check Redis instance status
gcloud redis instances describe $REDIS_INSTANCE_NAME --region=asia-southeast1

# Test connectivity from Cloud Shell
# (Note: This only works if you're on the same VPC)
telnet $REDIS_HOST $REDIS_PORT
```

#### Storage Permission Issues
```bash
# Check bucket permissions
gsutil iam get gs://$BUCKET_NAME

# Test file upload
echo "test" | gsutil cp - gs://$BUCKET_NAME/test.txt
gsutil rm gs://$BUCKET_NAME/test.txt
```

#### Cloud Run Deployment Issues
```bash
# Check service logs
gcloud run services logs read pas-workflow-app --region=asia-southeast1

# Check service configuration
gcloud run services describe pas-workflow-app --region=asia-southeast1

# Update service with new configuration
gcloud run services update pas-workflow-app \
  --region=asia-southeast1 \
  --memory=4Gi \
  --cpu=2
```

---

## 📞 Support and Resources

### Google Cloud Documentation
- [Cloud Run Documentation](https://cloud.google.com/run/docs)
- [Cloud SQL Documentation](https://cloud.google.com/sql/docs)
- [Cloud Storage Documentation](https://cloud.google.com/storage/docs)
- [Memorystore Documentation](https://cloud.google.com/memorystore/docs)
- [Cloud Build Documentation](https://cloud.google.com/build/docs)

### Cost Optimization
- [Cloud Billing Documentation](https://cloud.google.com/billing/docs)
- [Cost Management Best Practices](https://cloud.google.com/cost-management)

### Security Resources
- [Google Cloud Security Best Practices](https://cloud.google.com/security/best-practices)
- [IAM Best Practices](https://cloud.google.com/iam/docs/using-iam-securely)

---

## 📋 Environment Variables Reference

For easy reference, here are all the environment variables created during setup:

```bash
# Project Configuration
PROJECT_ID="pas-workflow-system"
PROJECT_NAME="PAS Publication Workflow System"

# Database Configuration
DB_INSTANCE_NAME="pas-workflow-db"
DB_NAME="pas_workflow"
DB_USER="pas_admin"
CONNECTION_NAME="$PROJECT_ID:asia-southeast1:$DB_INSTANCE_NAME"

# Storage Configuration
BUCKET_NAME="$PROJECT_ID-files"
STATIC_BUCKET_NAME="$PROJECT_ID-static"
BACKUP_BUCKET_NAME="$PROJECT_ID-backups"

# Redis Configuration
REDIS_INSTANCE_NAME="pas-workflow-cache"
REDIS_HOST="<retrieved-from-instance>"
REDIS_PORT="6379"

# Cloud Tasks Configuration
TASK_QUEUE_LOCATION="asia-southeast1"
EMAIL_QUEUE_NAME="email-processing"
FILE_QUEUE_NAME="file-processing"
WORKFLOW_QUEUE_NAME="workflow-processing"

# Vertex AI Configuration
VERTEX_AI_REGION="asia-southeast1"
ML_MODEL_NAME="reviewer-matcher"
DATASET_NAME="pas-manuscripts"
DATASET_ID="<retrieved-from-creation>"

# Service Accounts
APP_SERVICE_ACCOUNT="pas-workflow-app@$PROJECT_ID.iam.gserviceaccount.com"
BUILD_SERVICE_ACCOUNT="pas-workflow-build@$PROJECT_ID.iam.gserviceaccount.com"
NLP_SERVICE_ACCOUNT="pas-nlp-processor@$PROJECT_ID.iam.gserviceaccount.com"

# Cloud Run Configuration
SERVICE_URL="<retrieved-after-deployment>"

# Pub/Sub Topics
MANUSCRIPT_EVENTS_TOPIC="manuscript-events"
REVIEW_EVENTS_TOPIC="review-events"
WORKFLOW_EVENTS_TOPIC="workflow-events"
NOTIFICATION_EVENTS_TOPIC="notification-events"
```

Save these values in a secure location for future reference and maintenance tasks.

---

**📝 Note**: This guide provides a comprehensive production-ready setup. For development environments, you may choose to use smaller instance sizes and disable some security features to reduce costs. Always follow the principle of least privilege when configuring IAM roles and permissions.