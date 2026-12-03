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


def test_host_bookings_are_ordered_and_scoped_to_owned_properties():
    with TestClient(app) as client:
        assert client.get('/api/v1/hosts/me/bookings').status_code == 401
        for email, password in [('customer@example.com', 'Customer123!'), ('admin@example.com', 'Admin123!')]:
            assert client.get('/api/v1/hosts/me/bookings', headers=authorization(client, email, password)).status_code == 403
        for email in ['host@example.com', 'host.analytics@example.com', 'host.pending@example.com']:
            headers = authorization(client, email, 'Host123!')
            listing_ids = {row['id'] for row in client.get('/api/v1/hosts/me/listings', headers=headers).json()['data']}
            response = client.get('/api/v1/hosts/me/bookings', headers=headers)
            assert response.status_code == 200
            rows = response.json()['data']
            assert all(row['listingId'] in listing_ids for row in rows)
            assert [row['checkIn'] for row in rows] == sorted(row['checkIn'] for row in rows)
            if email == 'host@example.com':
                assert rows
                assert all(row['listingName'] and row['listingPhotoUrl'] for row in rows)
                assert any(row['checkOut'] < date.today().isoformat() for row in rows)
                assert any(row['checkIn'] > date.today().isoformat() for row in rows)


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
        assert len(reviewer_bookings.json()["data"]) >= 21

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


def test_proximity_search_sorts_by_distance_and_honours_the_radius():
    with TestClient(app) as client:
        check_in = date.today() + timedelta(days=220)
        # Downtown San Jose; seeded homes also exist in Palo Alto, Oakland, San Francisco and Berkeley.
        params = {
            "checkIn": check_in.isoformat(), "checkOut": (check_in + timedelta(days=2)).isoformat(), "guests": 1,
            "latitude": 37.3337, "longitude": -121.8907,
        }

        def found(radius=None):
            response = client.get("/api/v1/search/listings", params={**params, **({"radiusMiles": radius} if radius else {})})
            assert response.status_code == 200, response.text
            return response.json()["data"]

        nearby = found(10)
        assert nearby and {row["city"] for row in nearby} == {"San Jose"}
        wider = found(50)
        assert {"San Francisco", "Oakland"} <= {row["city"] for row in wider}
        distances = [row["distanceMiles"] for row in wider]
        assert distances == sorted(distances) and distances[-1] <= 50
        assert all(row["latitude"] is not None and row["longitude"] is not None for row in wider)
        assert len(found()) <= len(wider)
        for radius in (0, 101):
            assert client.get("/api/v1/search/listings", params={**params, "radiusMiles": radius}).status_code == 400
        plain = client.get("/api/v1/search/listings", params={key: params[key] for key in ("checkIn", "checkOut", "guests")}).json()["data"]
        assert plain and all(row["distanceMiles"] is None for row in plain)


def test_admin_removal_permissions_visibility_and_booking_history():
    with TestClient(app) as client:
        admin = authorization(client, "admin@example.com", "Admin123!")
        host = authorization(client, "host@example.com", "Host123!")
        customer = authorization(client, "customer@example.com", "Customer123!")
        payload = {
            "name": "Admin Removal Rental", "description": "A test rental",
            "address": "30 Test Street", "city": "Austin", "state": "TX", "zipCode": "78704",
            "pricePerNightCents": 10000, "maxGuests": 2,
        }
        for status in ("PENDING_APPROVAL", "APPROVED", "REJECTED"):
            created = client.post("/api/v1/listings", headers=host, json=payload)
            assert created.status_code == 201
            listing_id = created.json()["data"]["id"]
            path = f"/api/v1/admin/listings/{listing_id}"
            if status != "PENDING_APPROVAL":
                action = "approve" if status == "APPROVED" else "reject"
                client.post(f"{path}/{action}", headers=admin).raise_for_status()

            for headers, expected in (({}, 401), (host, 403), (customer, 403)):
                assert client.get("/api/v1/admin/listings", headers=headers).status_code == expected
                assert client.delete(path, headers=headers).status_code == expected
            rows = client.get("/api/v1/admin/listings", headers=admin).json()["data"]
            assert next(row for row in rows if row["id"] == listing_id)["status"] == status

            booking = {"listingId": listing_id, "checkIn": "2099-08-10", "checkOut": "2099-08-12", "guests": 1}
            if status == "APPROVED":
                booked = client.post("/api/v1/bookings", headers=customer, json=booking)
                assert booked.status_code == 201
                booking_id = booked.json()["data"]["id"]

            removed = client.delete(path, headers=admin)
            assert removed.status_code == 200
            assert removed.json() == {"data": None, "error": None}
            assert client.get(f"/api/v1/listings/{listing_id}", headers=host).json()["data"]["status"] == "REMOVED"
            for headers in ({}, customer):
                assert client.get(f"/api/v1/listings/{listing_id}", headers=headers).status_code == 404
            for queue in ("/api/v1/admin/listings", "/api/v1/admin/listings/pending"):
                assert all(row["id"] != listing_id for row in client.get(queue, headers=admin).json()["data"])
            search = client.get("/api/v1/search/listings", params={"checkIn": "2099-09-10", "checkOut": "2099-09-12", "guests": 1})
            assert search.status_code == 200
            assert all(row["id"] != listing_id for row in search.json()["data"])
            blocked = client.post("/api/v1/bookings", headers=customer, json=booking)
            assert blocked.status_code == 404
            assert blocked.json()["error"]["code"] == "LISTING_NOT_APPROVED"
            assert client.post(f"{path}/approve", headers=admin).status_code == 400
            assert client.delete(path, headers=admin).status_code == 200

            if status == "APPROVED":
                bookings = client.get("/api/v1/bookings", headers=customer).json()["data"]
                preserved = next(row for row in bookings if row["id"] == booking_id)
                assert preserved["status"] == "CONFIRMED"
                assert preserved["listingName"] == payload["name"]

        missing = client.delete("/api/v1/admin/listings/missing", headers=admin)
        assert missing.status_code == 404
        assert missing.json()["error"]["message"] == "Listing was not found"


def test_host_profile_privacy_and_shared_contact_hours():
    with TestClient(app) as client:
        client.post("/api/v1/auth/register", json={
            "name": "Contact Host", "email": "contact.host@example.com", "password": "Host123!", "role": "HOST",
        }).raise_for_status()
        host = authorization(client, "contact.host@example.com", "Host123!")
        other_host = authorization(client, "host.pending@example.com", "Host123!")
        customer = authorization(client, "customer@example.com", "Customer123!")
        other_customer = authorization(client, "customer.reviewed@example.com", "Customer123!")
        admin = authorization(client, "admin@example.com", "Admin123!")
        path = "/api/v1/hosts/me/profile"
        other_profile = client.get(path, headers=other_host).json()["data"]
        empty = client.get(path, headers=host).json()["data"]
        assert empty["phone"] == empty["contactEmail"] == ""
        assert len(empty["weeklyAvailability"]) == 7
        assert all(hours is None for hours in empty["weeklyAvailability"].values())
        profile = {
            "contactEmail": "guest-contact@example.com", "phone": "+1 (512) 555-0123",
            "timezone": "America/Los_Angeles", "weeklyAvailability": empty["weeklyAvailability"],
        }
        for headers, status in (({}, 401), (customer, 403), (admin, 403)):
            assert client.get(path, headers=headers).status_code == status
            assert client.put(path, headers=headers, json=profile).status_code == status

        bookings = []
        listing_ids = []
        for index in range(2):
            listing = client.post("/api/v1/listings", headers=host, json={
                "name": f"Contact Rental {index}", "description": "Test host contact privacy",
                "address": "40 Test Street", "city": "Austin", "state": "TX", "zipCode": "78704",
                "pricePerNightCents": 10000, "maxGuests": 2,
            })
            listing.raise_for_status()
            listing_id = listing.json()["data"]["id"]
            listing_ids.append(listing_id)
            client.post(f"/api/v1/admin/listings/{listing_id}/approve", headers=admin).raise_for_status()
            if index == 1:
                client.put(path, headers=host, json=profile).raise_for_status()
                search = client.get("/api/v1/search/listings", params={
                    "checkIn": "2099-10-10", "checkOut": "2099-10-12", "guests": 1,
                })
                assert any(row["id"] == listing_id for row in search.json()["data"])
            booked = client.post("/api/v1/bookings", headers=customer, json={
                "listingId": listing_id, "checkIn": "2099-10-10", "checkOut": "2099-10-12", "guests": 1,
            })
            assert booked.status_code == 201  # Host contact hours never restrict bookings.
            bookings.append(booked.json()["data"]["id"])
            if index == 0:
                missing = client.get(f"/api/v1/bookings/{bookings[0]}/host-contact", headers=customer)
                assert missing.status_code == 200
                assert missing.json()["data"] is None

        profile["weeklyAvailability"]["monday"] = {"start": "10:00", "end": "16:30"}
        assert client.put(path, headers=host, json=profile).json()["data"] == profile
        assert client.get(path, headers=host).json()["data"] == profile
        assert client.get(path, headers=other_host).json()["data"] == other_profile
        for booking_id in bookings:
            contact_path = f"/api/v1/bookings/{booking_id}/host-contact"
            for headers, status in (({}, 401), (other_customer, 403), (other_host, 403), (admin, 403)):
                assert client.get(contact_path, headers=headers).status_code == status
            response = client.get(contact_path, headers=customer)
            assert response.status_code == 200
            assert response.json()["data"] == {"name": "Contact Host", **profile}

        for listing_id in listing_ids:
            response = client.get(f"/api/v1/listings/{listing_id}")
            assert response.json()["data"]["status"] == "APPROVED"
            assert "contactEmail" not in response.json()["data"]
            assert profile["phone"] not in response.text
        assert "contactEmail" not in client.get("/api/v1/auth/me", headers=host).json()["data"]
        contact_path = f"/api/v1/bookings/{bookings[0]}/host-contact"
        client.post(f"/api/v1/bookings/{bookings[0]}/cancel", headers=customer).raise_for_status()
        assert client.get(contact_path, headers=customer).status_code == 403
        assert client.get("/api/v1/bookings/nonexistent/host-contact", headers=customer).status_code == 404


def test_seed_backfills_demo_host_profiles_and_preserves_edits():
    from sqlalchemy import create_engine, func, select
    from sqlalchemy.orm import Session

    from backend.app.db import Base
    from backend.app.models import Booking, HostProfile, Listing, Role, User
    from backend.app.modules.hosts import to_dict
    from backend.app.schemas import HostProfileInput
    from backend.app.seed import seed_demo_data

    engine = create_engine("sqlite://")
    try:
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            seed_demo_data(db)
            hosts = db.scalars(select(User).where(User.role == Role.HOST.value).order_by(User.email)).all()
            assert len(hosts) == 3
            profiles = [db.get(HostProfile, host.id) for host in hosts]
            assert all(profiles)
            assert len({profile.phone for profile in profiles}) == 3
            for host, profile in zip(hosts, profiles):
                validated = HostProfileInput.model_validate(to_dict(profile))
                assert validated.contactEmail == host.email
                assert any(hours is None for hours in validated.weeklyAvailability.values())
                assert any(hours is not None for hours in validated.weeklyAvailability.values())
            original_counts = [db.scalar(select(func.count()).select_from(model)) for model in (User, Listing, Booking)]
            seeded_listings = db.scalars(select(Listing).order_by(Listing.name)).all()
            assert all(len(listing.photo_urls) == 3 for listing in seeded_listings)
            seeded_listings[0].photo_urls = seeded_listings[0].photo_urls[:1]
            custom_order = list(reversed(seeded_listings[1].photo_urls))
            seeded_listings[1].photo_urls = custom_order
            profiles[0].phone = "+1 415 555 0199"
            profiles[0].timezone = "America/Los_Angeles"
            profiles[0].weekly_availability = {day: None for day in profiles[0].weekly_availability}
            edited = to_dict(profiles[0])
            db.delete(profiles[1])
            db.commit()
            seed_demo_data(db)
            db.expire_all()
            assert to_dict(db.get(HostProfile, hosts[0].id)) == edited
            assert db.get(HostProfile, hosts[1].id).contact_email == hosts[1].email
            assert db.scalar(select(func.count()).select_from(HostProfile)) == 3
            assert len(seeded_listings[0].photo_urls) == 1
            assert seeded_listings[1].photo_urls == custom_order
            assert [db.scalar(select(func.count()).select_from(model)) for model in (User, Listing, Booking)] == original_counts
    finally:
        engine.dispose()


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


def test_host_profile_rejects_invalid_contact_and_schedule():
    with TestClient(app) as client:
        host = authorization(client, "host@example.com", "Host123!")
        path = "/api/v1/hosts/me/profile"
        original = client.get(path, headers=host).json()["data"]
        for invalid in (
            {"contactEmail": "invalid"}, {"phone": "123"}, {"phone": "<script>alert(1)</script>"},
            {"phone": "+1 234 567 890 123 4567"}, {"timezone": "Mars/Olympus"}, {"timezone": "../UTC"},
            {"weeklyAvailability": {}}, {"hostId": "someone-else"},
            *({"weeklyAvailability": {**original["weeklyAvailability"], "monday": hours}} for hours in (
                {"start": "17:00", "end": "09:00"}, {"start": "09:00", "end": "09:00"},
                {"start": "24:00", "end": "25:00"}, {"start": "9:00", "end": "17:00"},
                {"start": "09:00"}, {"start": "09:00", "end": "17:00", "extra": True},
            )),
        ):
            response = client.put(path, headers=host, json={**original, **invalid})
            assert response.status_code == 400, response.text
            assert response.json()["error"]["code"] == "VALIDATION_ERROR"
            assert response.json()["error"]["fieldErrors"]
        assert client.get(path, headers=host).json()["data"] == original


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


def test_listing_amenities_are_validated_saved_and_shown_in_search():
    with TestClient(app) as client:
        host = authorization(client, "host.pending@example.com", "Host123!")
        admin = authorization(client, "admin@example.com", "Admin123!")
        payload = {
            "name": "Amenity Test Rental", "description": "A test rental",
            "address": "40 Test Street", "city": "Austin", "state": "TX", "zipCode": "78702",
            "pricePerNightCents": 10000, "maxGuests": 2, "amenities": ["Wi-Fi", "Pool", "Wi-Fi"],
        }
        invalid = client.post("/api/v1/listings", headers=host, json={**payload, "amenities": ["Helipad"]})
        assert invalid.status_code == 400
        assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"
        created = client.post("/api/v1/listings", headers=host, json=payload)
        assert created.status_code == 201
        listing = created.json()["data"]
        assert listing["amenities"] == ["Wi-Fi", "Pool"]
        updated = client.patch(f"/api/v1/listings/{listing['id']}", headers=host, json={**payload, "amenities": ["Kitchen"]})
        assert updated.json()["data"]["amenities"] == ["Kitchen"]
        client.post(f"/api/v1/admin/listings/{listing['id']}/approve", headers=admin).raise_for_status()

        check_in = date.today() + timedelta(days=200)
        params = {"checkIn": check_in.isoformat(), "checkOut": (check_in + timedelta(days=2)).isoformat(), "guests": 1}
        results = client.get("/api/v1/search/listings", params=params).json()["data"]
        assert next(row for row in results if row["id"] == listing["id"])["amenities"] == ["Kitchen"]
        assert "Wi-Fi" in next(row for row in results if row["name"] == "Sunny Austin Apartment")["amenities"]
        assert client.get(f"/api/v1/listings/{listing['id']}").json()["data"]["amenities"] == ["Kitchen"]


def test_listing_check_in_and_checkout_times_are_validated_shown_and_used_by_arrival_search():
    with TestClient(app) as client:
        host = authorization(client, "host.pending@example.com", "Host123!")
        admin = authorization(client, "admin@example.com", "Admin123!")
        payload = {
            "name": "Check-in Time Rental", "description": "A test rental",
            "address": "50 Test Street", "city": "Austin", "state": "TX", "zipCode": "78701",
            "pricePerNightCents": 10000, "maxGuests": 2,
        }
        for times in ({"checkInTime": "9am"}, {"checkOutTime": "24:00"}):
            invalid = client.post("/api/v1/listings", headers=host, json={**payload, **times})
            assert invalid.status_code == 400, times
        defaulted = client.post("/api/v1/listings", headers=host, json={**payload, "name": "Default Times Rental"}).json()["data"]
        assert (defaulted["checkInTime"], defaulted["checkOutTime"]) == ("15:00", "11:00")
        created = client.post("/api/v1/listings", headers=host, json={**payload, "checkInTime": "18:30", "checkOutTime": "10:00"}).json()["data"]
        listing_id = created["id"]
        client.post(f"/api/v1/admin/listings/{listing_id}/approve", headers=admin).raise_for_status()
        details = client.get(f"/api/v1/listings/{listing_id}").json()["data"]
        assert (details["checkInTime"], details["checkOutTime"]) == ("18:30", "10:00")

        check_in = date.today() + timedelta(days=210)

        def found(arrival=None):
            params = {"checkIn": check_in.isoformat(), "checkOut": (check_in + timedelta(days=1)).isoformat(), "guests": 1}
            if arrival:
                params["arrivalTime"] = arrival
            response = client.get("/api/v1/search/listings", params=params)
            assert response.status_code == 200, response.text
            return {row["id"]: row for row in response.json()["data"]}

        assert found()[listing_id]["checkInTime"] == "18:30"
        assert listing_id not in found("18:00")
        assert listing_id in found("18:30") and listing_id in found("23:00")
        assert all(row["checkInTime"] <= "16:00" for row in found("16:00").values())

        updated = client.patch(f"/api/v1/listings/{listing_id}", headers=host, json={**payload, "checkInTime": "12:00"})
        assert (updated.json()["data"]["checkInTime"], updated.json()["data"]["checkOutTime"]) == ("12:00", "11:00")

        invalid = client.get("/api/v1/search/listings", params={
            "checkIn": check_in.isoformat(), "checkOut": (check_in + timedelta(days=1)).isoformat(), "guests": 1, "arrivalTime": "25:00",
        })
        assert invalid.status_code == 400
