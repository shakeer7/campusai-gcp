variable "project_id" { type = string }
variable "region" { type = string }
variable "environment" { type = string }
variable "db_tier" { type = string }
variable "db_name" { type = string }
variable "db_username" { type = string }
variable "db_password" {
  type      = string
  sensitive = true
}

resource "google_sql_database_instance" "postgres" {
  name                = "campusai-${var.environment}-pg"
  project             = var.project_id
  region              = var.region
  database_version    = "POSTGRES_18"
  deletion_protection = var.environment == "prod"

  settings {
    tier              = var.db_tier
    edition           = "ENTERPRISE"
    availability_type = var.environment == "prod" ? "REGIONAL" : "ZONAL"
    disk_size         = 10
    disk_autoresize   = true

    backup_configuration {
      enabled                        = true
      point_in_time_recovery_enabled = var.environment == "prod"
    }

    ip_configuration {
      ipv4_enabled = true
    }
  }
}

resource "google_sql_database" "campusai" {
  name            = var.db_name
  project         = var.project_id
  instance        = google_sql_database_instance.postgres.name
  deletion_policy = "ABANDON"
}

resource "google_sql_user" "admin" {
  name            = var.db_username
  project         = var.project_id
  instance        = google_sql_database_instance.postgres.name
  password        = var.db_password
  deletion_policy = "ABANDON"
}

output "connection_name" {
  value = google_sql_database_instance.postgres.connection_name
}

output "public_ip_address" {
  value = google_sql_database_instance.postgres.public_ip_address
}
