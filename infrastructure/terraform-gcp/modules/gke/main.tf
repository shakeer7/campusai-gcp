variable "project_id" { type = string }
variable "region" { type = string }
variable "environment" { type = string }
variable "cluster_name" { type = string }
variable "network_self_link" { type = string }
variable "subnetwork_self_link" { type = string }

resource "google_container_cluster" "autopilot" {
  name                = var.cluster_name
  project             = var.project_id
  location            = var.region
  enable_autopilot    = true
  network             = var.network_self_link
  subnetwork          = var.subnetwork_self_link
  deletion_protection = var.environment == "prod"

  workload_identity_config {
    workload_pool = "${var.project_id}.svc.id.goog"
  }
}

output "cluster_name" {
  value = google_container_cluster.autopilot.name
}

output "cluster_endpoint" {
  value = google_container_cluster.autopilot.endpoint
}
