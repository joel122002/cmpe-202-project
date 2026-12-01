# GCP demo deployment

This Terraform deploys the existing application without changing its code or Docker files:

- Compute Engine regional Managed Instance Group
- VMs running the existing backend and frontend Dockerfiles
- External HTTP load balancer, with optional Google-managed HTTPS
- Cloud SQL for PostgreSQL using a private IP
- Single-zone database with automated backups disabled
- CPU autoscaling
- Demo seed data enabled on the backend
- Private Cloud Storage bucket for listing photos, shared by all app instances
- Dedicated app VM service account with bucket-scoped object create/read permissions

## Prerequisites

1. Install Terraform and the Google Cloud CLI.
2. Authenticate with `gcloud auth application-default login`.
3. Create a GCP project and enable billing.
4. Copy `terraform.tfvars.example` to `terraform.tfvars` and set `project_id`.

## Deploy

```powershell
terraform init
terraform plan
terraform apply
```

The HTTP URL and load-balancer IP are printed as outputs. If `domain_name` is set, point its DNS A record at that IP and wait for the managed certificate to become active before using HTTPS.

The photo bucket is named `${project_id}-vacation-rental-photos` and is printed as `photo_bucket`. Terraform enables the Storage and IAM APIs, creates the bucket with uniform access and public access prevention, and attaches a dedicated service account to the app VMs. Startup passes `PHOTO_BUCKET` to the backend. The existing `/api/*` load-balancer route also handles photo uploads and image delivery, so no new public bucket permissions, CORS rules, signing keys, or load-balancer routes are required.

Apply the updated Terraform configuration to provision photo storage and roll out the updated VM template. This repository change does not deploy it automatically. Locally, leave `PHOTO_BUCKET` unset to use filesystem uploads; Docker Compose persists these in `backend-data`. Photos are uploaded through the backend, which checks and sanitizes images before storing them.

## Destroy

```powershell
terraform destroy
```

The database password is stored in Terraform state because this is a demo deployment. Do not commit `terraform.tfvars` or the Terraform state files.

The photo bucket has `force_destroy = false`: Terraform will refuse to delete a non-empty bucket. Retain or explicitly manage stored photos before destroying this resource. Removing photos from a listing does not delete stored objects; automatic orphan cleanup is not implemented.

