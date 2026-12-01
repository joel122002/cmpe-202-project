from datetime import date, timedelta
from random import Random

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from backend.app import seed
from backend.app.db import Base
from backend.app.errors import APIError
from backend.app.models import Booking, BookingStatus, HostProfile, Listing, Review, Role, User
from backend.app.modules.common import nights
from backend.app.schemas import BookingInput, ReviewInput


@pytest.fixture
def seeded_db(monkeypatch):
    monkeypatch.setattr(seed, 'Random', lambda *args: Random(17))
    engine = create_engine('sqlite://')
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as db:
            seed.seed_demo_data(db)
            yield db
    finally:
        engine.dispose()


def snapshot(db):
    return {
        model.__tablename__: sorted(
            [tuple(repr(getattr(row, column.name)) for column in model.__table__.columns)
             for row in db.scalars(select(model)).all()]
        ) for model in (User, HostProfile, Listing, Booking, Review)
    }


def test_seed_rules_and_repeat_runs_preserve_all_data(seeded_db, monkeypatch):
    db = seeded_db
    bookings = db.scalars(select(Booking)).all()
    for booking in bookings:
        listing = db.get(Listing, booking.listing_id)
        assert listing.status == 'APPROVED'
        assert db.get(User, listing.host_id).role == 'HOST'
        assert db.get(User, booking.customer_id).role == 'CUSTOMER'
        BookingInput(listingId=listing.id, checkIn=booking.check_in, checkOut=booking.check_out, guests=booking.guests)
        assert booking.guests <= listing.max_guests
        assert booking.total_cost_cents == nights(booking.check_in, booking.check_out) * listing.price_per_night_cents
    confirmed = [booking for booking in bookings if booking.status == 'CONFIRMED']
    for index, first in enumerate(confirmed):
        for second in confirmed[index + 1:]:
            if first.listing_id == second.listing_id:
                assert first.check_out <= second.check_in or second.check_out <= first.check_in
    reviews = db.scalars(select(Review)).all()
    assert len({review.rating for review in reviews}) > 1
    assert len({review.comment for review in reviews}) > 1
    assert len({review.booking_id for review in reviews}) == len(reviews)
    for review in reviews:
        booking = db.get(Booking, review.booking_id)
        ReviewInput(rating=review.rating, comment=review.comment)
        assert booking.status == 'CONFIRMED'
        assert booking.check_out < date.today()
        assert review.listing_id == booking.listing_id
        assert review.customer_id == booking.customer_id
    original = snapshot(db)
    real_date = date
    for offset in (0, 1, 45, 366):
        class LaterDate(real_date):
            @classmethod
            def today(cls):
                return real_date.today() + timedelta(days=offset)
        monkeypatch.setattr(seed, 'date', LaterDate)
        seed.seed_demo_data(db)
        assert snapshot(db) == original


def test_seed_preserves_cancellations_reviews_and_listing_edits(seeded_db):
    db = seeded_db
    booking = db.scalars(select(Booking).where(Booking.status == 'CONFIRMED', Booking.check_in > date.today())).first()
    booking.status = 'CANCELLED'
    listing = db.get(Listing, booking.listing_id)
    listing.description = 'Host edited description'
    listing.price_per_night_cents += 500
    review = db.scalars(select(Review)).first()
    review.rating, review.comment = 2, 'Edited by the guest'
    db.commit()
    original = snapshot(db)
    seed.seed_demo_data(db)
    assert snapshot(db) == original


def test_seed_helpers_reject_invalid_data_and_skip_unavailable_stays(seeded_db):
    db = seeded_db
    listing = db.scalars(select(Listing).where(Listing.status == 'APPROVED')).first()
    host = db.get(User, listing.host_id)
    customer = seed.get_or_create_user(db, 'Seed Test', 'seed.test@example.com', 'Customer123!', Role.CUSTOMER)
    other = seed.get_or_create_user(db, 'Other Test', 'seed.other@example.com', 'Customer123!', Role.CUSTOMER)
    start = date(2090, 6, 10)
    def book(guest=customer, begin=start, end=start + timedelta(days=3), guests=1):
        return seed.get_or_create_booking(db, listing, guest, begin, end, guests, BookingStatus.CONFIRMED)
    with pytest.raises(ValidationError):
        book(guests=0)
    with pytest.raises(ValueError):
        book(guests=listing.max_guests + 1)
    with pytest.raises(ValueError):
        book(guest=host)
    with pytest.raises(APIError):
        book(end=start)
    with pytest.raises(APIError):
        book(end=start + timedelta(days=15))
    first = book()
    assert first is not None
    assert book(guest=other) is None
    assert seed.get_or_create_review(db, first, customer, 5, 'Too early') is None
    with pytest.raises(ValueError):
        seed.get_or_create_review(db, first, other, 5, 'Wrong guest')
    with pytest.raises(ValidationError):
        seed.get_or_create_review(db, first, customer, 6, 'Invalid rating')
    first.status = 'CANCELLED'
    db.flush()
    assert book(guest=other) is not None
    pending = db.scalars(select(Listing).where(Listing.status == 'PENDING_APPROVAL')).first()
    assert seed.get_or_create_booking(db, pending, customer, start, start + timedelta(days=2), 1, BookingStatus.CONFIRMED) is None


def test_seed_backfills_missing_amenities_and_times_and_keeps_host_choices(seeded_db):
    db = seeded_db
    listings = db.scalars(select(Listing).order_by(Listing.name)).all()
    assert all("Wi-Fi" in listing.amenities and len(listing.amenities) == 6 for listing in listings)
    assert all(listing.check_in_time and listing.check_out_time for listing in listings)
    upgraded, edited = listings[0], listings[1]
    upgraded.amenities = upgraded.check_in_time = upgraded.check_out_time = None
    edited.amenities, edited.check_in_time = [], "13:00"
    db.commit()
    seed.seed_demo_data(db)
    db.refresh(upgraded)
    db.refresh(edited)
    assert "Wi-Fi" in upgraded.amenities
    assert upgraded.check_in_time and upgraded.check_out_time
    assert edited.amenities == [] and edited.check_in_time == "13:00"


def test_add_missing_columns_upgrades_an_existing_listings_table():
    from sqlalchemy import inspect, text

    from backend.app.db import add_missing_columns

    engine = create_engine('sqlite://')
    try:
        with engine.begin() as connection:
            connection.execute(text("CREATE TABLE listings (id VARCHAR(36) PRIMARY KEY, name VARCHAR(160))"))
            connection.execute(text("INSERT INTO listings (id, name) VALUES ('old', 'Existing listing')"))
        add_missing_columns(engine)
        add_missing_columns(engine)
        columns = {column["name"] for column in inspect(engine).get_columns("listings")}
        assert {"amenities", "check_in_time", "check_out_time"} <= columns
        with engine.connect() as connection:
            assert connection.execute(text("SELECT name, amenities FROM listings")).one() == ("Existing listing", None)
    finally:
        engine.dispose()
