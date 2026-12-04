# CampusAI Google Cloud Platform (GCP) Deployment Guide

This guide describes how to deploy **CampusAI** on Google Cloud Platform using managed GCP services.

## Architecture Mapping (GCP Services)

| Capability | GCP Service | Configuration |
|:---|:---|:---|
| **LLM & Function Calling** | **Vertex AI (Gemini)** (`google-genai`) | `LLM_PROVIDER=vertexai`, `VERTEX_MODEL_ID=gemini-4-hydrogen` |
| **RAG Embeddings** | **Vertex AI Embeddings** | `VERTEX_EMBEDDING_MODEL_ID=gemini-embedding-001` (1024-dim) |
| **Vector & Relational DB** | **Cloud SQL for PostgreSQL 16 + pgvector** | `CLOUD_SQL_CONNECTION_NAME` Unix socket or TCP |
| **Document Storage** | **Google Cloud Storage (GCS)** | `GCS_BUCKET_DOCUMENTS` |
| **Multilingual Translation** | **Cloud Translation v3** | `GCP_TRANSLATE_ENABLED=true` |
| **Voice TTS & STT** | **Cloud Text-to-Speech & Speech-to-Text** | `en-IN-Neural2-A`, `hi-IN-Neural2-A`, `te-IN-Standard-A` |
| **Secrets Management** | **Secret Manager** | Mounted into Cloud Run / fetched via `app/core/secrets.py` |
| **Container Registry** | **Artifact Registry** | `<region>-docker.pkg.dev/<project>/campusai-<env>` |
| **Compute (Serverless)** | **Cloud Run v2** | `backend`, `frontend`, `mcp-server` |
| **Compute (Kubernetes)** | **GKE Autopilot + Workload Identity** | `helm/campusai/values-gcp.yaml` |
| **CI/CD** | **Cloud Build** or **GitHub Actions** | `cloudbuild.yaml` / `.github/workflows/deploy-gcp.yml` |

---

## 1. Prerequisites

- [Google Cloud CLI (`gcloud`)](https://cloud.google.com/sdk/docs/install)
- [Terraform >= 1.5](https://developer.hashicorp.com/terraform/downloads)
- An active GCP project with billing enabled (`gcloud auth login` and `gcloud auth application-default login`)

## 2. Provision Base Infrastructure with Terraform

Target GCP Project: **`gcp-devops-learning-514003`** (Project Number: **`978016312318`**)

```powershell
# PowerShell (Windows)
.\scripts\provision_gcp_infra.ps1 -ProjectId "gcp-devops-learning-514003" -Region "us-central1" -Environment "dev"
```

```bash
# Bash (Linux/macOS)
GCP_PROJECT_ID="gcp-devops-learning-514003" ./scripts/provision_gcp_infra.sh
```

This provisions:
- Required GCP APIs (`aiplatform`, `sqladmin`, `run`, `storage`, `translate`, `texttospeech`, `speech`, `secretmanager`, `artifactregistry`, `cloudbuild`)
- Artifact Registry Docker repository
- Cloud SQL PostgreSQL 16 instance + database + user
- GCS bucket with uniform bucket-level access and versioning
- Secret Manager secrets for DB password, JWT secret, and MCP API key
- Dedicated Service Account (`campusai-<env>-app-sa`) with least-privilege IAM & Workload Identity bindings

## 3. Build & Deploy via Cloud Build (Cloud Run)

```bash
gcloud builds submit \
  --config cloudbuild.yaml \
  --substitutions=_REGION=us-central1,_ENVIRONMENT=dev,_REPO=campusai-dev
```

Then enable `enable_cloud_run_services = true` in `infrastructure/terraform-gcp/terraform.tfvars` and run `terraform apply` to wire Cloud SQL Unix sockets (`/cloudsql/...`), Secret Manager secrets, and Vertex AI environment variables to all Cloud Run services.

## 4. Alternative: Deploy to GKE Autopilot with Helm

Set `enable_gke_autopilot = true` in Terraform, fetch cluster credentials, and deploy with Helm:

```bash
gcloud container clusters get-credentials campusai-gke --region us-central1 --project gcp-devops-learning-514003
helm upgrade --install campusai ./helm/campusai -f ./helm/campusai/values-gcp.yaml --namespace campusai --create-namespace
```
