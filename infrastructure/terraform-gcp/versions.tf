terraform {
  required_version = ">= 1.5.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 8.12.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }

  # Production GCS Remote State Backend
  # backend "gcs" {
  #   bucket = "campusai-terraform-state-prod"
  #   prefix = "environments/prod"
  # }
}

provider "google" {
  project = var.project_id
  region  = var.region

  default_labels = {
    project     = "campusai"
    environment = var.environment
    managed_by  = "terraform"
    compliance  = "cbit-academic-cloud"
  }
}
