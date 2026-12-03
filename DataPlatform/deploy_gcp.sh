#!/usr/bin/env bash
# Deploy Distributed Data Platform Application to Google Cloud Run
set -euo pipefail

# Configuration
SERVICE_NAME="distributed-data-app"
REGION="us-central1"
PROJECT_ID="${GCP_PROJECT:-$(gcloud config get-value project 2>/dev/null || echo "")}"

if [ -z "$PROJECT_ID" ]; then
    echo "ERROR: GCP project ID is not set. Run 'gcloud config set project <PROJECT_ID>' first."
    exit 1
fi

echo "=========================================================="
echo "Deploying ${SERVICE_NAME} to Google Cloud Run"
echo "Project: ${PROJECT_ID}"
echo "Region:  ${REGION}"
echo "=========================================================="

# Build and deploy directly from source via Cloud Build & Cloud Run
gcloud run deploy "$SERVICE_NAME" \
    --source . \
    --project "$PROJECT_ID" \
    --region "$REGION" \
    --platform managed \
    --allow-unauthenticated \
    --port 8080 \
    --memory 1Gi \
    --cpu 1 \
    --min-instances 0 \
    --max-instances 5

echo "Deployment completed successfully!"

