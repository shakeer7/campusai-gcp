variable "project_id" { type = string }
variable "environment" { type = string }
variable "bucket_name" { type = string }
variable "enable_gke_autopilot" {
  type    = bool
  default = false
}

resource "google_service_account" "app" {
  project      = var.project_id
  account_id   = "campusai-${var.environment}-app-sa"
  display_name = "CampusAI Application Service Account (${var.environment})"
}

locals {
  project_roles = [
    "roles/aiplatform.user",
    "roles/cloudsql.client",
    "roles/secretmanager.secretAccessor",
    "roles/cloudtranslate.user",
    "roles/logging.logWriter",
    "roles/monitoring.metricWriter",
  ]
}

resource "google_project_iam_member" "app_roles" {
  for_each = toset(local.project_roles)
  project  = var.project_id
  role     = each.value
  member   = "serviceAccount:${google_service_account.app.email}"
}

resource "google_storage_bucket_iam_member" "gcs_object_admin" {
  bucket = var.bucket_name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${google_service_account.app.email}"
}

output "app_service_account_email" {
  value = google_service_account.app.email
}

output "app_service_account_name" {
  value = google_service_account.app.name
}
