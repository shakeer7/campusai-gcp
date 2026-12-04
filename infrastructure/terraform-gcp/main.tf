# Master GCP Terraform Entrypoint for CampusAI
# Provisions: APIs, VPC, Artifact Registry, Cloud SQL (pgvector), GCS, Secret Manager, IAM, and Cloud Run / GKE

locals {
  effective_bucket_name = var.gcs_bucket_name != "" ? var.gcs_bucket_name : "campusai-academic-${var.project_id}-${var.environment}"

  required_apis = concat([
    "run.googleapis.com",
    "sqladmin.googleapis.com",
    "aiplatform.googleapis.com",
    "storage.googleapis.com",
    "translate.googleapis.com",
    "texttospeech.googleapis.com",
    "speech.googleapis.com",
    "secretmanager.googleapis.com",
    "artifactregistry.googleapis.com",
    "compute.googleapis.com",
    "cloudbuild.googleapis.com",
  ], var.enable_gke_autopilot ? ["container.googleapis.com"] : [])
}

resource "google_project_service" "apis" {
  for_each           = toset(local.required_apis)
  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}

module "networking" {
  source      = "./modules/networking"
  project_id  = var.project_id
  region      = var.region
  environment = var.environment
  depends_on  = [google_project_service.apis]
}

module "artifact_registry" {
  source      = "./modules/artifact_registry"
  project_id  = var.project_id
  region      = var.region
  environment = var.environment
  depends_on  = [google_project_service.apis]
}

module "gcs" {
  source      = "./modules/gcs"
  project_id  = var.project_id
  region      = var.region
  environment = var.environment
  bucket_name = local.effective_bucket_name
  depends_on  = [google_project_service.apis]
}

module "secrets" {
  source      = "./modules/secrets"
  project_id  = var.project_id
  environment = var.environment
  depends_on  = [google_project_service.apis]
}

module "cloud_sql_pgvector" {
  source      = "./modules/cloud_sql_pgvector"
  project_id  = var.project_id
  region      = var.region
  environment = var.environment
  db_tier     = var.db_tier
  db_name     = var.db_name
  db_username = var.db_username
  db_password = module.secrets.db_password
  depends_on  = [google_project_service.apis]
}

module "iam" {
  source               = "./modules/iam"
  project_id           = var.project_id
  environment          = var.environment
  bucket_name          = module.gcs.bucket_name
  enable_gke_autopilot = var.enable_gke_autopilot
  depends_on           = [google_project_service.apis]
}

module "cloud_run" {
  count                     = var.enable_cloud_run_services ? 1 : 0
  source                    = "./modules/cloud_run"
  project_id                = var.project_id
  region                    = var.region
  environment               = var.environment
  service_account_email     = module.iam.app_service_account_email
  cloud_sql_connection_name = module.cloud_sql_pgvector.connection_name
  db_name                   = var.db_name
  db_username               = var.db_username
  db_password_secret_id     = module.secrets.db_password_secret_id
  jwt_secret_id             = module.secrets.jwt_secret_id
  mcp_api_key_secret_id     = module.secrets.mcp_api_key_secret_id
  gcs_bucket_name           = module.gcs.bucket_name
  vertex_model_id           = var.vertex_model_id
  vertex_embedding_model_id = var.vertex_embedding_model_id
  backend_image             = var.backend_image != "" ? var.backend_image : "${module.artifact_registry.repository_url}/campusai-backend:latest"
  frontend_image            = var.frontend_image != "" ? var.frontend_image : "${module.artifact_registry.repository_url}/campusai-frontend:latest"
  mcp_image                 = var.mcp_image != "" ? var.mcp_image : "${module.artifact_registry.repository_url}/campusai-mcp:latest"
  depends_on                = [module.iam, module.cloud_sql_pgvector, module.gcs, module.secrets]
}

module "gke" {
  count                 = var.enable_gke_autopilot ? 1 : 0
  source                = "./modules/gke"
  project_id            = var.project_id
  region                = var.region
  environment           = var.environment
  cluster_name          = var.gke_cluster_name
  network_self_link     = module.networking.network_self_link
  subnetwork_self_link  = module.networking.subnetwork_self_link
  depends_on            = [google_project_service.apis, module.networking]
}

# Bind GKE Workload Identity after the GKE cluster creates the project's workload pool
resource "google_service_account_iam_member" "gke_workload_identity" {
  count              = var.enable_gke_autopilot ? 1 : 0
  service_account_id = module.iam.app_service_account_name
  role               = "roles/iam.workloadIdentityUser"
  member             = "serviceAccount:${var.project_id}.svc.id.goog[campusai/campusai-backend-sa]"
  depends_on         = [module.gke]
}
