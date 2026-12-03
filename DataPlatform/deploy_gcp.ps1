# Deploy Distributed Data Platform Application to Google Cloud Run (PowerShell)
param(
    [string]$ProjectId = $env:GCP_PROJECT,
    [string]$Region = "us-central1",
    [string]$ServiceName = "distributed-data-app"
)

$ErrorActionPreference = "Stop"

if (-not $ProjectId) {
    try {
        $ProjectId = (gcloud config get-value project 2>$null).Trim()
    } catch {}
}

if (-not $ProjectId) {
    Write-Error "GCP Project ID not set. Pass -ProjectId <ID> or run 'gcloud config set project <ID>'"
    exit 1
}

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "Deploying $ServiceName to Google Cloud Run" -ForegroundColor Green
Write-Host "Project: $ProjectId" -ForegroundColor Yellow
Write-Host "Region:  $Region" -ForegroundColor Yellow
Write-Host "==========================================================" -ForegroundColor Cyan

gcloud run deploy $ServiceName `
    --source . `
    --project $ProjectId `
    --region $Region `
    --platform managed `
    --allow-unauthenticated `
    --port 8080 `
    --memory 1Gi `
    --cpu 1 `
    --min-instances 0 `
    --max-instances 5

Write-Host "Deployment completed successfully!" -ForegroundColor Green

