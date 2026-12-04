variable "project_id" { type = string }
variable "environment" { type = string }

resource "random_password" "db_password" {
  length  = 24
  special = false
}

resource "random_password" "jwt_secret" {
  length  = 48
  special = false
}

resource "random_password" "mcp_api_key" {
  length  = 32
  special = false
}

resource "google_secret_manager_secret" "db_password" {
  project   = var.project_id
  secret_id = "campusai-${var.environment}-db-password"
  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_version" "db_password" {
  secret      = google_secret_manager_secret.db_password.id
  secret_data = random_password.db_password.result
}

resource "google_secret_manager_secret" "jwt_secret" {
  project   = var.project_id
  secret_id = "campusai-${var.environment}-jwt-secret"
  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_version" "jwt_secret" {
  secret      = google_secret_manager_secret.jwt_secret.id
  secret_data = random_password.jwt_secret.result
}

resource "google_secret_manager_secret" "mcp_api_key" {
  project   = var.project_id
  secret_id = "campusai-${var.environment}-mcp-api-key"
  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_version" "mcp_api_key" {
  secret      = google_secret_manager_secret.mcp_api_key.id
  secret_data = random_password.mcp_api_key.result
}

output "db_password" {
  value     = random_password.db_password.result
  sensitive = true
}

output "db_password_secret_id" {
  value = google_secret_manager_secret.db_password.secret_id
}

output "jwt_secret_id" {
  value = google_secret_manager_secret.jwt_secret.secret_id
}

output "mcp_api_key_secret_id" {
  value = google_secret_manager_secret.mcp_api_key.secret_id
}
