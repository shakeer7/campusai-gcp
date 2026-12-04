#!/usr/bin/env bash
set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:-$(gcloud config get-value project 2>/dev/null || echo 'gcp-devops-learning-514003')}"
REGION="${GCP_REGION:-us-central1}"
ENVIRONMENT="${ENVIRONMENT:-dev}"

if [ -z "$PROJECT_ID" ]; then
  PROJECT_ID="gcp-devops-learning-514003"
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TERRAFORM_DIR="${SCRIPT_DIR}/../infrastructure/terraform-gcp"

echo "============================================================"
echo "CampusAI: GCP Infrastructure Provisioning"
echo "Project: $PROJECT_ID | Region: $REGION | Env: $ENVIRONMENT"
echo "============================================================"

cd "$TERRAFORM_DIR"
terraform init
terraform plan \
  -var="project_id=${PROJECT_ID}" \
  -var="region=${REGION}" \
  -var="environment=${ENVIRONMENT}" \
  -var="enable_cloud_run_services=false" \
  -out="campusai_gcp.tfplan"

read -rp "Apply this Terraform plan to GCP? (y/n): " CONFIRM
if [ "$CONFIRM" = "y" ]; then
  terraform apply "campusai_gcp.tfplan"
  echo "GCP Base Infrastructure Provisioned!"
  echo "Run Cloud Build to build & deploy:"
  echo "  gcloud builds submit --config cloudbuild.yaml --substitutions=_REGION=${REGION},_ENVIRONMENT=${ENVIRONMENT},_REPO=campusai-${ENVIRONMENT}"
fi
