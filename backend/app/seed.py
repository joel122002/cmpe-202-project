from datetime import date, timedelta
from random import Random

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Booking, BookingStatus, HostProfile, Listing, ListingStatus, Review, Role, User
from .schemas import AMENITIES, BookingInput, ListingInput, RegisterRequest, ReviewInput, WEEKDAYS
from .security import hash_password
from .modules.common import nights

REVIEW_COMMENTS = {
    1: ["The noise made it difficult to sleep. This stay did not meet our expectations.", "The rooms needed more attention to cleaning, and we left disappointed."],
    2: ["The location was convenient, but the furnishings felt worn and the kitchen was missing essentials.", "Check-in took longer than expected. A few maintenance issues affected our visit."],
    3: ["A practical base for exploring the area. Comfortable enough, though a little noisy in the evening.", "The stay covered the basics. We liked the neighborhood but would have appreciated better lighting."],
    4: ["Easy check-in and a comfortable bed. We enjoyed the nearby cafes.", "A welcoming space with a useful kitchen. Parking took a little patience.", "A good place for a short break. The rooms were clean and the host was helpful."],
    5: ["We slept well and loved having breakfast in the sunny living room. Would happily return.", "Thoughtful touches, a spotless kitchen, and clear arrival instructions made this an easy trip.", "A lovely home base for our visit. Quiet evenings and plenty of space to relax."],
}

DEMO_PHOTOS = [
    "https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?w=900",
    "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85?w=900",
    "https://images.unsplash.com/photo-1564013799919-ab600027ffc6?w=900",
    "https://images.unsplash.com/photo-1449158743715-0a90ebb6d2d8?w=900",
]


def get_or_create_user(db: Session, name: str, email: str, password: str, role: Role) -> User:
    user = db.scalar(select(User).where(User.email == email))
    if user:
        return user
    RegisterRequest(name=name, email=email, password=password, role=role)
    user = User(name=name, email=email, password_hash=hash_password(password), role=role.value)
    db.add(user)
    db.flush()
    return user


def get_or_create_listing(db: Session, host: User, values: dict) -> Listing:
    listing = db.scalar(select(Listing).where(Listing.name == values["name"]))
    # Seeded by name, so each demo home keeps the same amenities in every database.
    rng = Random(values["name"])
    amenities = ["Wi-Fi", *rng.sample([item for item in AMENITIES if item != "Wi-Fi"], 5)]
    times = {
        "check_in_time": rng.choice(["14:00", "15:00", "16:00"]),
        "check_out_time": rng.choice(["10:00", "11:00", "12:00"]),
    }
    if listing:
        # Backfill rows created before these fields existed; values a host has saved are kept.
        if listing.amenities is None:
            listing.amenities = amenities
        for field, value in times.items():
            if getattr(listing, field) is None:
                setattr(listing, field, value)
        return listing
    if host.role != Role.HOST.value:
        raise ValueError("Demo listings must belong to a host")
    original_photos = values["photo_urls"]
    rng = Random()
    values = {**values, **times, "amenities": amenities, "photo_urls": [original_photos[0], *rng.sample([url for url in DEMO_PHOTOS if url != original_photos[0]], 2)]}
    # Validate the complete record with the same rules as the listing API.
    aliases = {
        "zip_code": "zipCode", "price_per_night_cents": "pricePerNightCents", "max_guests": "maxGuests",
        "photo_urls": "photoUrls", "check_in_time": "checkInTime", "check_out_time": "checkOutTime",
    }
    ListingInput(**{aliases.get(key, key): value for key, value in values.items() if key != "status"})
    listing = Listing(host_id=host.id, **values)
    db.add(listing)
    db.flush()
    return listing


def get_or_create_booking(
    db: Session,
    listing: Listing,
    customer: User,
    check_in: date,
    check_out: date,
    guests: int,
    status: BookingStatus,
) -> Booking | None:
    # shortcut: one demo stay per guest/property pair; add fixture IDs if repeat visits are needed.
    booking = db.scalar(
        select(Booking).where(
            Booking.listing_id == listing.id,
            Booking.customer_id == customer.id,
        )
        .order_by(Booking.created_at, Booking.id)
    )
    if booking:
        return booking
    data = BookingInput(listingId=listing.id, checkIn=check_in, checkOut=check_out, guests=guests)
    stay_nights = nights(data.checkIn, data.checkOut)
    if customer.role != Role.CUSTOMER.value or guests > listing.max_guests:
        raise ValueError("Demo bookings require a customer and guests within the property's capacity")
    if listing.status != ListingStatus.APPROVED.value:
        return None
    if status == BookingStatus.CONFIRMED and db.scalar(select(Booking.id).where(
        Booking.listing_id == listing.id, Booking.status == BookingStatus.CONFIRMED.value,
        Booking.check_in < check_out, Booking.check_out > check_in,
    )):
        return None
    booking = Booking(
        listing_id=listing.id,
        customer_id=customer.id,
        check_in=check_in,
        check_out=check_out,
        guests=guests,
        total_cost_cents=stay_nights * listing.price_per_night_cents,
        status=status.value,
    )
    db.add(booking)
    db.flush()
    return booking


def get_or_create_review(db: Session, booking: Booking | None, customer: User, rating: int, comment: str | None) -> Review | None:
    if booking is None:
        return None
    ReviewInput(rating=rating, comment=comment)
    if customer.role != Role.CUSTOMER.value or booking.customer_id != customer.id:
        raise ValueError("Demo reviews must belong to the customer who booked the stay")
    if booking.status != BookingStatus.CONFIRMED.value or booking.check_out >= date.today():
        return None
    review = db.scalar(select(Review).where(Review.booking_id == booking.id))
    if review:
        return review
    review = Review(
        booking_id=booking.id,
        listing_id=booking.listing_id,
        customer_id=customer.id,
        rating=rating,
        comment=comment,
    )
    db.add(review)
    db.flush()
    return review


def seed_demo_data(db: Session) -> None:
    """Add varied demo fixtures once, preserving existing bookings, reviews, and edits."""
    admin = get_or_create_user(db, "Demo Admin", "admin@example.com", "Admin123!", Role.ADMIN)
    host = get_or_create_user(db, "Approved Host", "host@example.com", "Host123!", Role.HOST)
    pending_host = get_or_create_user(db, "Pending Host", "host.pending@example.com", "Host123!", Role.HOST)
    analytics_host = get_or_create_user(db, "Analytics Host", "host.analytics@example.com", "Host123!", Role.HOST)
    for owner, phone, zone, start, end, unavailable in (
        (host, "+1 512 555 0100", "America/Chicago", "09:00", "17:00", {"saturday", "sunday"}),
        (pending_host, "+1 512 555 0101", "America/Chicago", "10:00", "18:00", {"monday", "sunday"}),
        (analytics_host, "+1 212 555 0102", "America/New_York", "08:00", "16:00", {"sunday"}),
    ):
        if db.get(HostProfile, owner.id) is None:
            db.add(HostProfile(
                host_id=owner.id, contact_email=owner.email, phone=phone, timezone=zone,
                weekly_availability={
                    day: None if day in unavailable else {"start": start, "end": end}
                    for day in WEEKDAYS
                },
            ))
    search_customer = get_or_create_user(db, "Search Customer", "customer@example.com", "Customer123!", Role.CUSTOMER)
    cancel_customer = get_or_create_user(db, "Cancellation Customer", "customer.cancel@example.com", "Customer123!", Role.CUSTOMER)
    review_customer = get_or_create_user(db, "Review Customer", "customer.review@example.com", "Customer123!", Role.CUSTOMER)
    reviewed_customer = get_or_create_user(db, "Reviewed Customer", "customer.reviewed@example.com", "Customer123!", Role.CUSTOMER)
    cancelled_customer = get_or_create_user(db, "Cancelled Customer", "customer.cancelled@example.com", "Customer123!", Role.CUSTOMER)
    review_author = get_or_create_user(db, "Seed Review Author", "reviewer@example.com", "Reviewer123!", Role.CUSTOMER)

    approved = get_or_create_listing(db, host, {
        "name": "Sunny Austin Apartment",
        "description": "A simple two-bedroom apartment near downtown Austin.",
        "address": "1 Main Street",
        "city": "Austin",
        "state": "TX",
        "zip_code": "78701",
        "latitude": 30.2672,
        "longitude": -97.7431,
        "price_per_night_cents": 12500,
        "max_guests": 4,
        "photo_urls": ["https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?w=900"],
        "status": ListingStatus.APPROVED.value,
    })
    pending = get_or_create_listing(db, pending_host, {
        "name": "Pending Hill Country Cabin",
        "description": "A cabin awaiting admin approval.",
        "address": "2 Oak Road",
        "city": "Austin",
        "state": "TX",
        "zip_code": "78702",
        "latitude": 30.27,
        "longitude": -97.72,
        "price_per_night_cents": 18000,
        "max_guests": 3,
        "photo_urls": ["https://images.unsplash.com/photo-1449158743715-0a90ebb6d2d8?w=900"],
        "status": ListingStatus.PENDING_APPROVAL.value,
    })
    booked = get_or_create_listing(db, host, {
        "name": "Booked Downtown Loft",
        "description": "A demo listing with unavailable dates.",
        "address": "3 Congress Avenue",
        "city": "Austin",
        "state": "TX",
        "zip_code": "78703",
        "latitude": 30.28,
        "longitude": -97.75,
        "price_per_night_cents": 15000,
        "max_guests": 2,
        "photo_urls": ["https://images.unsplash.com/photo-1505693416388-ac5ce068fe85?w=900"],
        "status": ListingStatus.APPROVED.value,
    })
    analytics_listing = get_or_create_listing(db, analytics_host, {
        "name": "Analytics Family Home",
        "description": "An approved home used for host analytics.",
        "address": "4 River Road",
        "city": "Austin",
        "state": "TX",
        "zip_code": "78704",
        "latitude": 30.25,
        "longitude": -97.76,
        "price_per_night_cents": 20000,
        "max_guests": 6,
        "photo_urls": ["https://images.unsplash.com/photo-1564013799919-ab600027ffc6?w=900"],
        "status": ListingStatus.APPROVED.value,
    })
    listing_photos = DEMO_PHOTOS
    additional_listings = [
        ("host@example.com", {
            "name": "Willow Glen Garden Stay", "description": "A bright stay near Willow Glen shops and cafes.",
            "address": "1201 Lincoln Avenue", "city": "San Jose", "state": "CA", "zip_code": "95125",
            "latitude": 37.3062, "longitude": -121.8907, "price_per_night_cents": 16800, "max_guests": 4,
            "photo_urls": [listing_photos[0]], "status": ListingStatus.APPROVED.value,
        }),
        ("host@example.com", {
            "name": "Downtown San Jose Loft", "description": "A walkable loft close to downtown San Jose dining.",
            "address": "88 South Market Street", "city": "San Jose", "state": "CA", "zip_code": "95113",
            "latitude": 37.3302, "longitude": -121.8896, "price_per_night_cents": 18200, "max_guests": 2,
            "photo_urls": [listing_photos[1]], "status": ListingStatus.APPROVED.value,
        }),
        ("host@example.com", {
            "name": "North San Jose Modern", "description": "A modern apartment near North San Jose offices.",
            "address": "2250 Orchard Parkway", "city": "San Jose", "state": "CA", "zip_code": "95134",
            "latitude": 37.4146, "longitude": -121.9292, "price_per_night_cents": 15700, "max_guests": 3,
            "photo_urls": [listing_photos[2]], "status": ListingStatus.APPROVED.value,
        }),
        ("host@example.com", {
            "name": "Almaden Valley Home", "description": "A quiet home with easy access to Almaden trails.",
            "address": "6100 Camden Avenue", "city": "San Jose", "state": "CA", "zip_code": "95120",
            "latitude": 37.2325, "longitude": -121.8799, "price_per_night_cents": 21400, "max_guests": 6,
            "photo_urls": [listing_photos[3]], "status": ListingStatus.APPROVED.value,
        }),
        ("host@example.com", {
            "name": "Mission Bay Sunlit Flat", "description": "A sunny flat near San Francisco waterfront parks.",
            "address": "700 Terry Francois Boulevard", "city": "San Francisco", "state": "CA", "zip_code": "94107",
            "latitude": 37.7687, "longitude": -122.3873, "price_per_night_cents": 23900, "max_guests": 3,
            "photo_urls": [listing_photos[0]], "status": ListingStatus.APPROVED.value,
        }),
        ("host@example.com", {
            "name": "Bernal Heights Retreat", "description": "A cozy retreat with neighborhood views in San Francisco.",
            "address": "300 Cortland Avenue", "city": "San Francisco", "state": "CA", "zip_code": "94110",
            "latitude": 37.7397, "longitude": -122.4148, "price_per_night_cents": 22600, "max_guests": 4,
            "photo_urls": [listing_photos[1]], "status": ListingStatus.APPROVED.value,
        }),
        ("host@example.com", {
            "name": "Lake Merritt Apartment", "description": "A comfortable apartment steps from Lake Merritt.",
            "address": "1900 Madison Street", "city": "Oakland", "state": "CA", "zip_code": "94610",
            "latitude": 37.8044, "longitude": -122.2585, "price_per_night_cents": 17200, "max_guests": 3,
            "photo_urls": [listing_photos[2]], "status": ListingStatus.APPROVED.value,
        }),
        ("host@example.com", {
            "name": "Rockridge Family Home", "description": "A family-friendly home near Rockridge restaurants.",
            "address": "5400 College Avenue", "city": "Oakland", "state": "CA", "zip_code": "94618",
            "latitude": 37.8408, "longitude": -122.2517, "price_per_night_cents": 19800, "max_guests": 5,
            "photo_urls": [listing_photos[3]], "status": ListingStatus.APPROVED.value,
        }),
        ("host@example.com", {
            "name": "Palo Alto Courtyard Stay", "description": "A calm courtyard stay near Stanford and downtown Palo Alto.",
            "address": "400 University Avenue", "city": "Palo Alto", "state": "CA", "zip_code": "94301",
            "latitude": 37.4450, "longitude": -122.1619, "price_per_night_cents": 24500, "max_guests": 3,
            "photo_urls": [listing_photos[0]], "status": ListingStatus.APPROVED.value,
        }),
        ("host@example.com", {
            "name": "Berkeley Hills Hideaway", "description": "A peaceful hideaway above Berkeley with bay views.",
            "address": "1400 Spruce Street", "city": "Berkeley", "state": "CA", "zip_code": "94709",
            "latitude": 37.8796, "longitude": -122.2678, "price_per_night_cents": 18700, "max_guests": 4,
            "photo_urls": [listing_photos[1]], "status": ListingStatus.APPROVED.value,
        }),
        ("host@example.com", {
            "name": "South Lake Union Studio", "description": "A compact studio near Seattle waterfront offices.",
            "address": "500 Westlake Avenue N", "city": "Seattle", "state": "WA", "zip_code": "98109",
            "latitude": 47.6247, "longitude": -122.3395, "price_per_night_cents": 17600, "max_guests": 2,
            "photo_urls": [listing_photos[2]], "status": ListingStatus.APPROVED.value,
        }),
        ("host@example.com", {
            "name": "Capitol Hill Denver Flat", "description": "A stylish flat close to Denver parks and dining.",
            "address": "900 East 11th Avenue", "city": "Denver", "state": "CO", "zip_code": "80218",
            "latitude": 39.7346, "longitude": -104.9750, "price_per_night_cents": 14900, "max_guests": 3,
            "photo_urls": [listing_photos[3]], "status": ListingStatus.APPROVED.value,
        }),
        ("host@example.com", {
            "name": "River North City Stay", "description": "A convenient Chicago stay near galleries and restaurants.",
            "address": "350 North Orleans Street", "city": "Chicago", "state": "IL", "zip_code": "60654",
            "latitude": 41.8897, "longitude": -87.6376, "price_per_night_cents": 19200, "max_guests": 4,
            "photo_urls": [listing_photos[0]], "status": ListingStatus.APPROVED.value,
        }),
        ("host@example.com", {
            "name": "South Beach Miami Escape", "description": "A bright escape near South Beach and the ocean.",
            "address": "1200 Collins Avenue", "city": "Miami Beach", "state": "FL", "zip_code": "33139",
            "latitude": 25.7814, "longitude": -80.1300, "price_per_night_cents": 21800, "max_guests": 4,
            "photo_urls": [listing_photos[1]], "status": ListingStatus.APPROVED.value,
        }),
        ("host@example.com", {
            "name": "Chelsea Brownstone", "description": "A warm brownstone stay in the heart of Chelsea.",
            "address": "210 West 22nd Street", "city": "New York", "state": "NY", "zip_code": "10011",
            "latitude": 40.7442, "longitude": -73.9994, "price_per_night_cents": 26500, "max_guests": 4,
            "photo_urls": [listing_photos[2]], "status": ListingStatus.APPROVED.value,
        }),
        ("host@example.com", {
            "name": "Back Bay Townhouse", "description": "A classic Boston stay close to the Public Garden.",
            "address": "125 Newbury Street", "city": "Boston", "state": "MA", "zip_code": "02116",
            "latitude": 42.3505, "longitude": -71.0785, "price_per_night_cents": 23100, "max_guests": 4,
            "photo_urls": [listing_photos[3]], "status": ListingStatus.APPROVED.value,
        }),
        ("host@example.com", {
            "name": "Music Row Guesthouse", "description": "A comfortable guesthouse near Nashville music venues.",
            "address": "1600 West End Avenue", "city": "Nashville", "state": "TN", "zip_code": "37203",
            "latitude": 36.1512, "longitude": -86.8070, "price_per_night_cents": 16300, "max_guests": 4,
            "photo_urls": [listing_photos[0]], "status": ListingStatus.APPROVED.value,
        }),
        ("host@example.com", {
            "name": "Pearl District Loft", "description": "A modern loft near Portland galleries and coffee shops.",
            "address": "1200 Northwest Marshall Street", "city": "Portland", "state": "OR", "zip_code": "97209",
            "latitude": 45.5282, "longitude": -122.6845, "price_per_night_cents": 15400, "max_guests": 3,
            "photo_urls": [listing_photos[1]], "status": ListingStatus.APPROVED.value,
        }),
    ]
    rng = Random()
    seeded_listings = [approved, pending, booked, analytics_listing]
    for _, values in additional_listings:
        values = {**values,
            "price_per_night_cents": max(100, round(values["price_per_night_cents"] * rng.uniform(0.8, 1.2) / 100) * 100),
            "max_guests": rng.randint(2, 6),
        }
        seeded_listings.append(get_or_create_listing(db, rng.choice([host, analytics_host]), values))
    # Anchor fixtures to the first seed, so later startup dates cannot move the demo stays.
    today = min(admin.created_at.date(), date.today())
    get_or_create_booking(db, approved, cancel_customer, today + timedelta(days=7), today + timedelta(days=10), 2, BookingStatus.CONFIRMED)
    get_or_create_booking(db, booked, search_customer, today + timedelta(days=10), today + timedelta(days=13), 2, BookingStatus.CONFIRMED)
    get_or_create_booking(db, analytics_listing, cancelled_customer, today + timedelta(days=14), today + timedelta(days=16), 2, BookingStatus.CANCELLED)
    get_or_create_booking(db, approved, review_customer, today - timedelta(days=8), today - timedelta(days=5), 2, BookingStatus.CONFIRMED)
    past_reviewed = get_or_create_booking(db, analytics_listing, reviewed_customer, today - timedelta(days=12), today - timedelta(days=9), 3, BookingStatus.CONFIRMED)
    get_or_create_review(db, past_reviewed, reviewed_customer, 5, "Already reviewed demo stay.")
    get_or_create_booking(db, seeded_listings[4], review_customer, today - timedelta(days=1), today + timedelta(days=2), 2, BookingStatus.CONFIRMED)
    reviewers = [review_author]
    for index, name in enumerate(["Maya Chen", "Daniel Brooks", "Ava Patel", "Noah Rivera", "Sofia Bennett", "Liam Okafor", "Emma Torres"], start=2):
        reviewers.append(get_or_create_user(db, name, f"reviewer.{index}@example.com", "Reviewer123!", Role.CUSTOMER))
    for listing in seeded_listings:
        if listing.status != ListingStatus.APPROVED.value:
            continue
        # The saved listing ID gives each database its own varied, repeatable fixture choices.
        rng = Random(listing.id)
        guests = [review_author, *rng.sample(reviewers[1:], rng.randint(2, len(reviewers) - 1))]
        check_out = today - timedelta(days=rng.randint(25, 35))
        for customer in guests:
            check_in = check_out - timedelta(days=rng.randint(1, 14))
            review_booking = get_or_create_booking(
                db, listing, customer, check_in, check_out,
                rng.randint(1, listing.max_guests), BookingStatus.CONFIRMED,
            )
            rating = rng.choices([1, 2, 3, 4, 5], weights=[1, 2, 4, 8, 10])[0]
            comment = rng.choice(REVIEW_COMMENTS[rating]) if rng.random() < 0.9 else None
            get_or_create_review(db, review_booking, customer, rating, comment)
            check_out = check_in - timedelta(days=rng.randint(1, 7))
        check_in = today + timedelta(days=rng.randint(21, 60))
        get_or_create_booking(
            db, listing, search_customer, check_in, check_in + timedelta(days=rng.randint(1, 14)),
            rng.randint(1, listing.max_guests), BookingStatus.CONFIRMED,
        )
        check_in = today + timedelta(days=rng.randint(20, 75))
        get_or_create_booking(
            db, listing, cancelled_customer, check_in, check_in + timedelta(days=rng.randint(1, 14)),
            rng.randint(1, listing.max_guests), BookingStatus.CANCELLED,
        )
    db.commit()
