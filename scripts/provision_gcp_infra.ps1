# ==============================================================================
# CampusAI: Automated GCP Infrastructure Provisioner (Terraform + Cloud Run)
# ==============================================================================

param(
    [Parameter(Mandatory=$false)]
    [string]$ProjectId = $env:GCP_PROJECT_ID,
    [Parameter(Mandatory=$false)]
    [string]$Region = "us-central1",
    [Parameter(Mandatory=$false)]
    [string]$Environment = "dev"
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "CampusAI: GCP Infrastructure Provisioning" -ForegroundColor Cyan
Write-Host "Services: Vertex AI, Cloud SQL (pgvector), GCS, Secret Manager, Artifact Registry, Cloud Run" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Cyan

if (-not (Get-Command terraform -ErrorAction SilentlyContinue)) {
    Write-Error "Terraform is not installed or not in PATH. Install from https://terraform.io."
    exit 1
}

if (-not (Get-Command gcloud -ErrorAction SilentlyContinue)) {
    Write-Error "Google Cloud CLI (gcloud) is not installed or not in PATH."
    exit 1
}

if (-not $ProjectId) {
    $ProjectId = (gcloud config get-value project 2>$null).Trim()
}
if (-not $ProjectId) {
    $ProjectId = "gcp-devops-learning-514003"
}

Write-Host "Target GCP Project : $ProjectId" -ForegroundColor Yellow
Write-Host "Target Region      : $Region" -ForegroundColor Yellow
Write-Host "Environment        : $Environment" -ForegroundColor Yellow

$TerraformDir = Join-Path $PSScriptRoot "..\infrastructure\terraform-gcp"
Push-Location $TerraformDir

try {
    Write-Host "`nStep 1: Initializing Terraform..." -ForegroundColor Yellow
    terraform init

    Write-Host "`nStep 2: Planning GCP base infrastructure (APIs, Artifact Registry, Cloud SQL, GCS, Secret Manager, IAM)..." -ForegroundColor Yellow
    terraform plan `
        -var "project_id=$ProjectId" `
        -var "region=$Region" `
        -var "environment=$Environment" `
        -var "enable_cloud_run_services=false" `
        -out "campusai_gcp.tfplan"

    $confirm = Read-Host "`nApply this Terraform plan to GCP project '$ProjectId'? (y/n)"
    if ($confirm -eq "y") {
        terraform apply "campusai_gcp.tfplan"

        $registryUrl = terraform output -raw artifact_registry_url
        $sqlConn = terraform output -raw cloud_sql_connection_name
        $bucket = terraform output -raw gcs_bucket_name

        Write-Host "`nGCP Base Infrastructure Provisioned!" -ForegroundColor Green
        Write-Host "  Artifact Registry : $registryUrl"
        Write-Host "  Cloud SQL Instance: $sqlConn"
        Write-Host "  GCS Bucket        : $bucket"
        Write-Host "`nNext Step: Build & deploy containers with Cloud Build:" -ForegroundColor Cyan
        Write-Host "  gcloud builds submit --config cloudbuild.yaml --substitutions=_REGION=$Region,_ENVIRONMENT=$Environment,_REPO=campusai-$Environment" -ForegroundColor White
    } else {
        Write-Host "Provisioning skipped." -ForegroundColor Yellow
    }
} finally {
    Pop-Location
}
