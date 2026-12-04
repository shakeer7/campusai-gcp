# CampusAI: End-to-End Local GCP Infra Provisioning & GitHub Actions Deployment

This guide details the exact step-by-step workflow to:
1. **Provision GCP Infrastructure locally** with Terraform (`infrastructure/terraform-gcp`).
2. **Deploy the application through GitHub Actions** (`.github/workflows/deploy-gcp.yml`) or Cloud Build (`cloudbuild.yaml`).

---

## Architecture Flow

```mermaid
sequenceDiagram
    autonumber
    actor Dev as Developer
    participant Local as Local Machine (Terraform)
    participant GCP as Google Cloud Platform
    participant GitHub as GitHub Actions CI/CD
    participant AR as Artifact Registry
    participant App as CampusAI Cloud Run Services

    Dev->>Local: Run .\scripts\provision_gcp_infra.ps1
    Local->>GCP: Provision APIs, VPC, Cloud SQL (pgvector), GCS, Artifact Registry, Secret Manager, IAM
    GCP-->>Local: Return Endpoints (Cloud SQL, GCS, Artifact Registry URL)
    Dev->>GitHub: Set Repository Secrets (GCP_PROJECT_ID, WIF/SA)
    Dev->>GitHub: git push origin main
    GitHub->>GitHub: Step 1: Run Automated Pytest Suite
    GitHub->>AR: Step 2: Build & Push Backend, Frontend, MCP Containers
    GitHub->>App: Step 3: Deploy Services to Cloud Run
```

---

## Phase 1: Provision GCP Infrastructure Locally

Run the automated provisioning script from your terminal:

### On Windows (PowerShell):
```powershell
.\scripts\provision_gcp_infra.ps1 -ProjectId "your-gcp-project-id" -Region "us-central1" -Environment "dev"
```

### On macOS / Linux (Bash):
```bash
chmod +x scripts/provision_gcp_infra.sh
GCP_PROJECT_ID="your-gcp-project-id" ./scripts/provision_gcp_infra.sh
```

### What gets provisioned on GCP:
- **GCP APIs**: `aiplatform`, `sqladmin`, `run`, `storage`, `translate`, `texttospeech`, `speech`, `secretmanager`, `artifactregistry`, `cloudbuild`.
- **Cloud SQL PostgreSQL 16**: Managed instance with `pgvector` support.
- **Google Cloud Storage (GCS) Bucket**: Encrypted bucket for academic PDFs.
- **Artifact Registry**: Docker repository for `campusai-backend`, `campusai-frontend`, and `campusai-mcp`.
- **IAM & Workload Identity**: Least-privilege service account for Vertex AI, Cloud SQL, GCS, and Secret Manager.
- **Secret Manager**: Secure storage for database passwords, JWT secret, and MCP API key.

---

## Phase 2: Configure GitHub Repository & Secrets

In your GitHub repository:
1. Navigate to **Settings** ➔ **Secrets and variables** ➔ **Actions**.
2. Add:
   - `GCP_PROJECT_ID`: Your GCP Project ID
   - `GCP_WIF_PROVIDER` & `GCP_SERVICE_ACCOUNT` (or `GCP_SA_KEY`): Workload Identity Federation or service account credentials.

---

## Phase 3: Automated CI/CD Execution in GitHub Actions

Once pushed to `main`, GitHub Actions triggers `.github/workflows/deploy-gcp.yml`:

1. **Stage 1: Test & Verify**:
   - Executes the backend `pytest` suite (`backend/tests`).
2. **Stage 2: Container Image Build & Push + Cloud Run Deploy**:
   - Builds Docker images for `campusai-backend`, `campusai-frontend`, and `campusai-mcp`.
   - Pushes images to GCP Artifact Registry and deploys services to Cloud Run.
