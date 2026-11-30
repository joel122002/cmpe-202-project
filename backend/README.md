# FastAPI backend

## Run locally

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API starts at `http://localhost:8000`. Swagger documentation is at `/docs`.

The default database is SQLite. Set `DATABASE_URL` to a PostgreSQL URL for deployment. Demo data is enabled by default.

## Demo accounts

```text
customer@example.com / Customer123!
host@example.com     / Host123!
admin@example.com    / Admin123!
reviewer@example.com / Reviewer123!
```

The seeded reviewer account owns a past booking and review for each approved demo property. Each approved property gets 3–8 past guest stays with varied ratings and comments, plus future and cancelled reservations. Pending properties receive no bookings or reviews. The named core demo scenarios keep their existing credentials and dates relative to the first seed. New extra properties vary in price, capacity, host, and photo order.

Seed helpers validate stay lengths, guest capacity, property approval, customer ownership, and review eligibility, and skip conflicting confirmed dates. Saved guest/property pairs and the first seed date keep runs on later days from creating duplicate stays or changing saved fixtures. Existing cancellations, edits, and reviews are preserved. Rerunning does not repair legacy overlaps or refresh old fixtures. Set `SEED_DEMO_DATA=false` when restarting an existing app without adding seed data.

## Listing photo uploads

Install the updated requirements before restarting the backend: `pip install -r requirements.txt`.

`POST /api/v1/hosts/me/photos` accepts one multipart field named `photo` per request and requires a host token. The UI uploads a multi-file selection in order. JPEG, PNG, and WebP images are supported, with limits of 10 MiB and 20 megapixels per photo. The server verifies and decodes each image, applies EXIF orientation, removes metadata, and stores a JPEG with a generated name. Success returns `data: { "url": "/api/v1/photos/{hostId}/{photoId}.jpg" }`.

Without `PHOTO_BUCKET`, files go to `PHOTO_UPLOAD_DIR` (default `./uploads`, relative to the backend process working directory). Docker Compose sets this to `/app/data/uploads` inside the existing persistent backend volume. With `PHOTO_BUCKET` set, the backend uses Google Application Default Credentials to create and read objects in that private bucket. No service-account key file is needed on the GCP VMs.

`GET /api/v1/photos/{hostId}/{photoId}.jpg` serves listing images publicly through the API with JPEG content type and caching. The bucket itself stays private. Uploads use unique object names and do not overwrite existing photos.

Save the returned paths in the listing's existing ordered `photoUrls` array. Removing a photo from that array detaches it from the listing; uploaded files, including uploads from abandoned forms, remain stored. Automatic orphan cleanup is not implemented.

## Tests

From the repository root:

```powershell
backend\.venv\Scripts\python -m pytest backend/tests -q
```

The prototype uses `Base.metadata.create_all()` at startup. `shortcut: replace startup schema creation with Alembic migrations before production data exists.`
