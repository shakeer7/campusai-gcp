variable "project_id" {
  type        = string
  description = "Google Cloud Project ID for CampusAI deployment"
}

variable "region" {
  type        = string
  description = "Target GCP region (e.g., us-central1, asia-south1)"
  default     = "us-central1"
}

variable "environment" {
  type        = string
  description = "Environment name (dev, staging, prod)"
  default     = "dev"
}

variable "db_tier" {
  type        = string
  description = "Cloud SQL PostgreSQL 16 machine tier (db-f1-micro for dev/free-credit, db-custom-2-4096 for prod)"
  default     = "db-f1-micro"
}

variable "db_name" {
  type        = string
  description = "Initial Cloud SQL PostgreSQL database name"
  default     = "campusai_db"
}

variable "db_username" {
  type        = string
  description = "Cloud SQL PostgreSQL admin username"
  default     = "campusai_admin"
}

variable "gcs_bucket_name" {
  type        = string
  description = "Globally unique GCS bucket name for academic PDFs and RAG documents"
  default     = ""
}

variable "vertex_model_id" {
  type        = string
  description = "Vertex AI Gemini model ID"
  default     = "gemini-4-hydrogen"
}

variable "vertex_embedding_model_id" {
  type        = string
  description = "Vertex AI embedding model ID"
  default     = "gemini-embedding-001"
}

variable "enable_cloud_run_services" {
  type        = bool
  description = "Provision Cloud Run v2 services (enable after container images exist in Artifact Registry)"
  default     = false
}

variable "enable_gke_autopilot" {
  type        = bool
  description = "Provision a GKE Autopilot cluster with Workload Identity for Helm/ArgoCD deployments"
  default     = false
}

variable "gke_cluster_name" {
  type        = string
  description = "Name of the GKE Autopilot cluster"
  default     = "campusai-gke"
}

variable "backend_image" {
  type        = string
  description = "Artifact Registry image URI for FastAPI backend"
  default     = ""
}

variable "frontend_image" {
  type        = string
  description = "Artifact Registry image URI for Next.js frontend"
  default     = ""
}

variable "mcp_image" {
  type        = string
  description = "Artifact Registry image URI for MCP server"
  default     = ""
}
