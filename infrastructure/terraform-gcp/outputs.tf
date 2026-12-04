output "project_id" {
  description = "GCP Project ID"
  value       = var.project_id
}

output "region" {
  description = "GCP Region"
  value       = var.region
}

output "artifact_registry_url" {
  description = "Artifact Registry Docker repository URL"
  value       = module.artifact_registry.repository_url
}

output "cloud_sql_connection_name" {
  description = "Cloud SQL PostgreSQL 16 connection name (for Cloud Run / Auth Proxy)"
  value       = module.cloud_sql_pgvector.connection_name
}

output "cloud_sql_public_ip" {
  description = "Cloud SQL PostgreSQL public IP address"
  value       = module.cloud_sql_pgvector.public_ip_address
}

output "gcs_bucket_name" {
  description = "Google Cloud Storage bucket name for academic documents"
  value       = module.gcs.bucket_name
}

output "app_service_account_email" {
  description = "GCP Service Account email with Vertex AI, GCS, Cloud SQL, Translate & Speech permissions"
  value       = module.iam.app_service_account_email
}

output "cloud_run_frontend_url" {
  description = "Deployed Cloud Run frontend URL (when enable_cloud_run_services = true)"
  value       = var.enable_cloud_run_services ? module.cloud_run[0].frontend_url : null
}

output "cloud_run_backend_url" {
  description = "Deployed Cloud Run backend URL (when enable_cloud_run_services = true)"
  value       = var.enable_cloud_run_services ? module.cloud_run[0].backend_url : null
}

output "gke_cluster_name" {
  description = "GKE Autopilot cluster name (when enable_gke_autopilot = true)"
  value       = var.enable_gke_autopilot ? module.gke[0].cluster_name : null
}
