resource "google_project_service" "storage" {
  service            = "storage.googleapis.com"
  disable_on_destroy = false
}

resource "google_project_service" "iam" {
  service            = "iam.googleapis.com"
  disable_on_destroy = false
}

resource "google_storage_bucket" "photos" {
  name                        = "${var.project_id}-vacation-rental-photos"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false

  depends_on = [google_project_service.storage]
}

resource "google_service_account" "app" {
  account_id   = "vacation-rental-app"
  display_name = "Vacation rental application"

  depends_on = [google_project_service.iam]
}

resource "google_storage_bucket_iam_member" "app_photos" {
  for_each = toset(["roles/storage.objectCreator", "roles/storage.objectViewer"])
  bucket   = google_storage_bucket.photos.name
  role     = each.value
  member   = "serviceAccount:${google_service_account.app.email}"
}
