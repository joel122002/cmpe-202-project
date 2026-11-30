import os
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

test_directory = TemporaryDirectory()
db_path = Path(test_directory.name) / "test_api.db"

os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
os.environ["AUTH_SECRET"] = "test-secret"
os.environ["SEED_DEMO_DATA"] = "true"
os.environ["PHOTO_BUCKET"] = ""
os.environ["PHOTO_UPLOAD_DIR"] = str(Path(test_directory.name) / "photos")

from fastapi.testclient import TestClient

from backend.app.main import app


def token(client: TestClient, email: str, password: str) -> str:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["data"]["token"]


def authorization(client: TestClient, email: str, password: str) -> dict:
    return {"Authorization": f"Bearer {token(client, email, password)}"}


def test_core_customer_host_admin_flow():
    with TestClient(app) as client:
        host_token = token(client, "host@example.com", "Host123!")
        admin_token = token(client, "admin@example.com", "Admin123!")
        customer_token = token(client, "customer@example.com", "Customer123!")
        review_token = token(client, "customer.review@example.com", "Customer123!")
        reviewed_token = token(client, "customer.reviewed@example.com", "Customer123!")
        review_author_token = token(client, "reviewer@example.com", "Reviewer123!")

        available = client.get(
            "/api/v1/search/listings",
            params={
                "checkIn": (date.today() + timedelta(days=1)).isoformat(),
                "checkOut": (date.today() + timedelta(days=3)).isoformat(),
                "guests": 2,
            },
        )
        assert available.status_code == 200
        available_by_name = {row["name"]: row for row in available.json()["data"]}
        for name in ("Sunny Austin Apartment", "Analytics Family Home"):
            assert available_by_name[name]["photoUrls"]
            assert available_by_name[name]["reviewCount"] >= 1

        reviewer_bookings = client.get(
            "/api/v1/bookings",
            headers={"Authorization": f"Bearer {review_author_token}"},
        )
        assert reviewer_bookings.status_code == 200
        assert len(reviewer_bookings.json()["data"]) >= 22

        review_bookings = client.get("/api/v1/bookings", headers={"Authorization": f"Bearer {review_token}"})
        assert review_bookings.json()["data"][0]["listingPhotoUrl"]
        reviewed_bookings = client.get("/api/v1/bookings", headers={"Authorization": f"Bearer {reviewed_token}"})
        assert reviewed_bookings.json()["data"][0]["listingPhotoUrl"]

        registration = client.post(
            "/api/v1/auth/register",
            json={"name": "Second Customer", "email": "second@example.com", "password": "Second123!", "role": "CUSTOMER"},
        )
        assert registration.status_code == 201
        second_token = token(client, "second@example.com", "Second123!")

        created = client.post(
            "/api/v1/listings",
            headers={"Authorization": f"Bearer {host_token}"},
            json={
                "name": "Test Rental",
                "description": "A test rental",
                "address": "10 Test Street",
                "city": "Austin",
                "state": "TX",
                "zipCode": "78704",
                "latitude": 30.25,
                "longitude": -97.75,
                "pricePerNightCents": 10000,
                "maxGuests": 2,
                "photoUrls": ["https://example.com/test-rental.jpg"],
            },
        )
        assert created.status_code == 201
        listing_id = created.json()["data"]["id"]

        approved = client.post(
            f"/api/v1/admin/listings/{listing_id}/approve",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert approved.status_code == 200
        assert approved.json()["data"]["status"] == "APPROVED"

        locations = client.get("/api/v1/search/locations")
        assert locations.status_code == 200
        assert {"city": "Austin", "state": "TX", "zipCodes": ["78701", "78703", "78704"]} in locations.json()["data"]
        assert {"city": "San Jose", "state": "CA", "zipCodes": ["95113", "95120", "95125", "95134"]} in locations.json()["data"]
        assert len({location["state"] for location in locations.json()["data"]}) >= 10

        booking = {
            "listingId": listing_id,
            "checkIn": "2099-07-10",
            "checkOut": "2099-07-14",
            "guests": 2,
        }
        search = client.get("/api/v1/search/listings", params={**booking, "listingId": None})
        assert search.status_code == 200
        assert any(row["id"] == listing_id for row in search.json()["data"])

        invalid_city = client.get(
            "/api/v1/search/listings",
            params={**booking, "city": "Not a seeded city", "listingId": None},
        )
        assert invalid_city.status_code == 400
        invalid_state = client.get(
            "/api/v1/search/listings",
            params={**booking, "city": "Austin", "state": "CA", "listingId": None},
        )
        assert invalid_state.status_code == 400

        first_booking = client.post(
            "/api/v1/bookings",
            headers={"Authorization": f"Bearer {customer_token}"},
            json=booking,
        )
        assert first_booking.status_code == 201
        assert first_booking.json()["data"]["listingName"] == "Test Rental"
        assert first_booking.json()["data"]["listingPhotoUrl"] == "https://example.com/test-rental.jpg"

        overlap = client.post(
            "/api/v1/bookings",
            headers={"Authorization": f"Bearer {second_token}"},
            json=booking,
        )
        assert overlap.status_code == 409
        assert overlap.json()["error"]["code"] == "BOOKING_DATE_UNAVAILABLE"

        booking_id = first_booking.json()["data"]["id"]
        cancelled = client.post(
            f"/api/v1/bookings/{booking_id}/cancel",
            headers={"Authorization": f"Bearer {customer_token}"},
        )
        assert cancelled.status_code == 200
        assert cancelled.json()["data"]["status"] == "CANCELLED"

        past_bookings = client.get(
            "/api/v1/bookings",
            headers={"Authorization": f"Bearer {review_token}"},
        )
        past_booking = next(row for row in past_bookings.json()["data"] if row["checkOut"] < date.today().isoformat())
        review = client.post(
            f"/api/v1/bookings/{past_booking['id']}/review",
            headers={"Authorization": f"Bearer {review_token}"},
            json={"rating": 5, "comment": "Great demo stay."},
        )
        assert review.status_code == 201

        analytics = client.get(
            "/api/v1/admin/analytics",
            params={"periodDays": 30},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert analytics.status_code == 200
        assert analytics.json()["data"]["totalListings"] >= 1


def test_request_validation_and_business_error_codes():
    with TestClient(app) as client:
        host = authorization(client, "host@example.com", "Host123!")
        invalid_login = client.post(
            "/api/v1/auth/login", json={"email": "host@example.com", "password": "wrong"},
        )
        assert invalid_login.status_code == 401
        assert invalid_login.json()["error"]["code"] == "AUTH_INVALID_CREDENTIALS"

        listing = {
            "name": "Request Validation Rental",
            "description": "A test rental",
            "address": "10 Test Street",
            "city": "Austin",
            "state": "TX",
            "zipCode": "78704",
            "pricePerNightCents": 10000,
            "maxGuests": 2,
        }
        invalid_listing = client.post("/api/v1/listings", headers=host, json={**listing, "status": "APPROVED"})
        assert invalid_listing.status_code == 400
        assert "status" in invalid_listing.json()["error"]["fieldErrors"]

        created = client.post("/api/v1/listings", headers=host, json=listing)
        assert created.status_code == 201
        listing_id = created.json()["data"]["id"]
        edited = client.patch(f"/api/v1/listings/{listing_id}", headers=host, json={**listing, "latitude": 30.2672})
        assert edited.status_code == 200
        assert edited.json()["data"]["latitude"] == 30.2672
        assert client.delete(f"/api/v1/listings/{listing_id}", headers=host).status_code == 200
        assert client.get(f"/api/v1/listings/{listing_id}", headers=host).json()["data"]["status"] == "REMOVED"

        customer = authorization(client, "customer@example.com", "Customer123!")
        booking = {"listingId": listing_id, "checkIn": "2099-07-10", "checkOut": "2099-07-10", "guests": 1}
        invalid_dates = client.post("/api/v1/bookings", headers=customer, json=booking)
        assert invalid_dates.status_code == 400
        assert invalid_dates.json()["error"]["code"] == "BOOKING_DATE_INVALID"

        reviewer = authorization(client, "customer.reviewed@example.com", "Customer123!")
        booking = client.get("/api/v1/bookings", headers=reviewer).json()["data"][0]
        duplicate = client.post(f"/api/v1/bookings/{booking['id']}/review", headers=reviewer, json={"rating": 4})
        assert duplicate.status_code == 409
        assert duplicate.json()["error"]["code"] == "REVIEW_ALREADY_EXISTS"


def test_address_search_uses_coordinates_and_requires_a_pair():
    with TestClient(app) as client:
        params = {
            "checkIn": (date.today() + timedelta(days=1)).isoformat(),
            "checkOut": (date.today() + timedelta(days=3)).isoformat(),
            "guests": 2,
            "latitude": 30.2672,
            "longitude": -97.7431,
        }
        response = client.get("/api/v1/search/listings", params=params)
        assert response.status_code == 200
        assert response.json()["data"]
        incomplete = client.get("/api/v1/search/listings", params={**params, "longitude": None})
        assert incomplete.status_code == 400


def photo_bytes(color="red"):
    from io import BytesIO
    from PIL import Image

    output = BytesIO()
    image = Image.new("RGB", (20, 10), color)
    exif = image.getexif()
    exif[0x010E] = "Private image metadata"
    image.save(output, format="JPEG", exif=exif)
    return output.getvalue()


def test_photo_upload_permissions_and_listing_order():
    from io import BytesIO
    from PIL import Image

    with TestClient(app) as client:
        host = authorization(client, "host@example.com", "Host123!")
        customer = authorization(client, "customer@example.com", "Customer123!")
        admin = authorization(client, "admin@example.com", "Admin123!")
        for headers, status in (({}, 401), (customer, 403), (admin, 403)):
            assert client.post("/api/v1/hosts/me/photos", headers=headers, files={"photo": ("test.jpg", photo_bytes(), "image/jpeg")}).status_code == status
        urls = []
        for color in ("red", "green", "blue"):
            response = client.post("/api/v1/hosts/me/photos", headers=host, files={"photo": ("../../test.jpg", photo_bytes(color), "image/jpeg")})
            assert response.status_code == 201, response.text
            url = response.json()["data"]["url"]
            assert url.startswith("/api/v1/photos/") and ".." not in url
            downloaded = client.get(url)
            assert downloaded.status_code == 200
            assert downloaded.headers["content-type"] == "image/jpeg"
            assert downloaded.headers["x-content-type-options"] == "nosniff"
            with Image.open(BytesIO(downloaded.content)) as image:
                assert image.size == (20, 10)
                assert not image.getexif()
            urls.append(url)
        assert len(set(urls)) == 3
        listing = {
            "name": "Uploaded Photo Rental", "description": "A photo carousel test",
            "address": "50 Test Street", "city": "Austin", "state": "TX", "zipCode": "78704",
            "pricePerNightCents": 10000, "maxGuests": 2, "photoUrls": urls,
        }
        response = client.post("/api/v1/listings", headers=host, json=listing)
        assert response.status_code == 201
        listing_id = response.json()["data"]["id"]
        assert response.json()["data"]["photoUrls"] == urls
        client.post(f"/api/v1/admin/listings/{listing_id}/approve", headers=admin).raise_for_status()
        listing["photoUrls"] = [urls[2], urls[0], urls[1]]
        reordered = client.patch(f"/api/v1/listings/{listing_id}", headers=host, json=listing)
        assert reordered.status_code == 200
        assert reordered.json()["data"]["status"] == "PENDING_APPROVAL"
        assert reordered.json()["data"]["photoUrls"] == listing["photoUrls"]
        client.post(f"/api/v1/admin/listings/{listing_id}/approve", headers=admin).raise_for_status()
        assert client.get(f"/api/v1/listings/{listing_id}").json()["data"]["photoUrls"] == listing["photoUrls"]
        rows = client.get("/api/v1/search/listings", params={"checkIn": "2099-11-10", "checkOut": "2099-11-12", "guests": 1}).json()["data"]
        assert next(row for row in rows if row["id"] == listing_id)["photoUrls"] == listing["photoUrls"]
        listing["photoUrls"] = [urls[0]]
        assert client.patch(f"/api/v1/listings/{listing_id}", headers=host, json=listing).json()["data"]["photoUrls"] == [urls[0]]
        assert client.get("/api/v1/photos/00000000-0000-0000-0000-000000000000/00000000-0000-0000-0000-000000000000.jpg").status_code == 404
        assert client.get("/api/v1/photos/invalid/invalid.jpg").status_code == 400


def test_photo_upload_rejects_invalid_and_oversized_images(monkeypatch):
    from io import BytesIO
    from PIL import Image
    from backend.app.modules import photos

    with TestClient(app) as client:
        host = authorization(client, "host@example.com", "Host123!")
        for raw in (b"", b"<svg onload='alert(1)'/>", b"not an image"):
            response = client.post("/api/v1/hosts/me/photos", headers=host, files={"photo": ("fake.jpg", raw, "image/jpeg")})
            assert response.status_code == 400
            assert response.json()["error"]["code"] == "PHOTO_INVALID"
        for format, mime in (("PNG", "image/png"), ("WEBP", "image/webp")):
            output = BytesIO()
            Image.new("RGB", (10, 10)).save(output, format=format)
            assert client.post("/api/v1/hosts/me/photos", headers=host, files={"photo": ("image", output.getvalue(), mime)}).status_code == 201
        with monkeypatch.context() as patch:
            patch.setattr(photos, "MAX_PHOTO_BYTES", 10)
            response = client.post("/api/v1/hosts/me/photos", headers=host, files={"photo": ("large.jpg", photo_bytes(), "image/jpeg")})
            assert response.status_code == 400
            assert response.json()["error"]["code"] == "PHOTO_TOO_LARGE"
        with monkeypatch.context() as patch:
            patch.setattr(photos, "MAX_PHOTO_PIXELS", 100)
            response = client.post("/api/v1/hosts/me/photos", headers=host, files={"photo": ("large.jpg", photo_bytes(), "image/jpeg")})
            assert response.status_code == 400
            assert response.json()["error"]["code"] == "PHOTO_TOO_LARGE"
        with monkeypatch.context() as patch:
            def fail_write(*_):
                raise OSError("private disk failure")
            patch.setattr(Path, "write_bytes", fail_write)
            response = client.post("/api/v1/hosts/me/photos", headers=host, files={"photo": ("image.jpg", photo_bytes(), "image/jpeg")})
            assert response.status_code == 503
            assert "private disk failure" not in response.text


def test_gcs_photo_upload_read_and_storage_errors(monkeypatch):
    from unittest.mock import Mock
    from google.api_core.exceptions import Forbidden, NotFound
    from backend.app.modules import photos

    cloud_bucket = Mock()
    monkeypatch.setattr(photos.get_settings(), "photo_bucket", "test-photo-bucket")
    monkeypatch.setattr(photos, "bucket", lambda: cloud_bucket)
    with TestClient(app) as client:
        host = authorization(client, "host@example.com", "Host123!")
        response = client.post("/api/v1/hosts/me/photos", headers=host, files={"photo": ("image.jpg", photo_bytes(), "image/jpeg")})
        assert response.status_code == 201
        url = response.json()["data"]["url"]
        object_name = url.removeprefix("/api/v1/photos/")
        cloud_bucket.blob.assert_called_with(object_name)
        upload = cloud_bucket.blob.return_value.upload_from_string
        assert upload.call_args.kwargs == {"content_type": "image/jpeg", "if_generation_match": 0}
        content = upload.call_args.args[0]
        cloud_bucket.blob.return_value.download_as_bytes.return_value = content
        assert client.get(url).content == content
        cloud_bucket.blob.return_value.download_as_bytes.side_effect = NotFound("missing")
        assert client.get(url).status_code == 404
        cloud_bucket.blob.return_value.download_as_bytes.side_effect = Forbidden("private cloud failure")
        assert client.get(url).status_code == 503
        upload.side_effect = Forbidden("private cloud failure")
        response = client.post("/api/v1/hosts/me/photos", headers=host, files={"photo": ("image.jpg", photo_bytes(), "image/jpeg")})
        assert response.status_code == 503
        assert "private cloud failure" not in response.text


def test_analytics_uses_bounded_periods_and_excludes_cancelled_bookings():
    with TestClient(app) as client:
        client.post(
            "/api/v1/auth/register",
            json={"name": "Analytics Window Host", "email": "window@example.com", "password": "Host123!", "role": "HOST"},
        ).raise_for_status()
        host = authorization(client, "window@example.com", "Host123!")
        admin = authorization(client, "admin@example.com", "Admin123!")
        customer = authorization(client, "customer@example.com", "Customer123!")
        created = client.post(
            "/api/v1/listings", headers=host,
            json={
                "name": "Analytics Window Rental",
                "description": "A test rental",
                "address": "20 Test Street",
                "city": "Austin",
                "state": "TX",
                "zipCode": "78704",
                "pricePerNightCents": 10000,
                "maxGuests": 2,
            },
        )
        assert created.status_code == 201
        listing_id = created.json()["data"]["id"]
        client.post(f"/api/v1/admin/listings/{listing_id}/approve", headers=admin).raise_for_status()

        today = datetime.now(UTC).date()
        for offset in (-62, -35, -8, -5, 3):
            check_in = today + timedelta(days=offset)
            result = client.post(
                "/api/v1/bookings", headers=customer,
                json={
                    "listingId": listing_id,
                    "checkIn": check_in.isoformat(),
                    "checkOut": (check_in + timedelta(days=1)).isoformat(),
                    "guests": 1,
                },
            )
            assert result.status_code == 201
            if offset == -5:
                booking_id = result.json()["data"]["id"]
                client.post(f"/api/v1/bookings/{booking_id}/cancel", headers=customer).raise_for_status()

        for period, expected in ((30, 1), (60, 2), (90, 3)):
            response = client.get("/api/v1/hosts/me/analytics", params={"periodDays": period}, headers=host)
            assert response.status_code == 200
            assert response.json()["data"] == {
                "periodDays": period,
                "totalListings": 1,
                "totalBookings": expected,
                "bookingsByZipCode": [{"zipCode": "78704", "bookingCount": expected}],
            }
