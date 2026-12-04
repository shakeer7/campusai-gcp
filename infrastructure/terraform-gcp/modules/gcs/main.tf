variable "project_id" { type = string }
variable "region" { type = string }
variable "environment" { type = string }
variable "bucket_name" { type = string }

resource "google_storage_bucket" "documents" {
  name                        = var.bucket_name
  project                     = var.project_id
  location                    = var.region
  uniform_bucket_level_access = true
  force_destroy               = var.environment != "prod"

  versioning {
    enabled = true
  }

  lifecycle_rule {
    condition {
      num_newer_versions = 5
    }
    action {
      type = "Delete"
    }
  }
}

output "bucket_name" {
  value = google_storage_bucket.documents.name
}
