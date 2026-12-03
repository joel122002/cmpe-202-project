from datetime import date
from typing import Any, Literal, get_args
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from .models import BookingStatus, ListingStatus, Role


class ErrorBody(BaseModel):
    code: str
    message: str
    fieldErrors: dict[str, str] = Field(default_factory=dict)


class Envelope(BaseModel):
    data: Any | None = None
    error: ErrorBody | None = None


class RequestBody(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RegisterRequest(RequestBody):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Role


class LoginRequest(RequestBody):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    name: str
    email: EmailStr
    role: Role

    model_config = ConfigDict(from_attributes=True)


class AuthData(BaseModel):
    token: str
    user: UserOut


WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
Weekday = Literal["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


CLOCK_TIME = r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$"
# Used for listings saved before check-in and checkout times existed.
DEFAULT_CHECK_IN, DEFAULT_CHECK_OUT = "15:00", "11:00"


class ContactHours(RequestBody):
    start: str = Field(pattern=CLOCK_TIME)
    end: str = Field(pattern=CLOCK_TIME)

    @model_validator(mode="after")
    def ordered_hours(self):
        if self.start >= self.end:
            raise ValueError("Contact hours must end after they start on the same day")
        return self


class HostProfileInput(RequestBody):
    model_config = ConfigDict(str_strip_whitespace=True)

    contactEmail: EmailStr = Field(max_length=255)
    phone: str = Field(min_length=7, max_length=30, pattern=r"^\+?[0-9 ()-]+$")
    timezone: str = Field(min_length=1, max_length=100)
    weeklyAvailability: dict[Weekday, ContactHours | None]

    @field_validator("phone")
    @classmethod
    def valid_phone(cls, value):
        if not 7 <= sum(char.isdigit() for char in value) <= 15:
            raise ValueError("Phone number must contain 7 to 15 digits")
        return value

    @field_validator("timezone")
    @classmethod
    def valid_timezone(cls, value):
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError("Choose a valid IANA timezone, such as America/Los_Angeles")
        return value

    @field_validator("weeklyAvailability")
    @classmethod
    def full_week(cls, value):
        if set(value) != set(WEEKDAYS):
            raise ValueError("Provide all seven weekdays; use null for unavailable days")
        return value


Amenity = Literal[
    "Wi-Fi", "Kitchen", "Free parking", "Air conditioning", "Heating", "Washer", "Dryer", "TV",
    "Dedicated workspace", "Pool", "Hot tub", "Pet friendly", "EV charger", "Self check-in",
]
AMENITIES = get_args(Amenity)


class ListingInput(RequestBody):
    name: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=1)
    address: str = Field(min_length=1, max_length=255)
    city: str = Field(min_length=1, max_length=80)
    state: str = Field(min_length=1, max_length=40)
    zipCode: str = Field(min_length=1, max_length=20)
    latitude: float | None = None
    longitude: float | None = None
    pricePerNightCents: int = Field(gt=0)
    maxGuests: int = Field(gt=0)
    photoUrls: list[str] = Field(default_factory=list)
    amenities: list[Amenity] = Field(default_factory=list)
    checkInTime: str = Field(default=DEFAULT_CHECK_IN, pattern=CLOCK_TIME)
    checkOutTime: str = Field(default=DEFAULT_CHECK_OUT, pattern=CLOCK_TIME)

    @field_validator("amenities")
    @classmethod
    def unique_amenities(cls, value):
        return list(dict.fromkeys(value))


class ListingOut(BaseModel):
    id: str
    hostId: str
    name: str
    description: str
    address: str
    city: str
    state: str
    zipCode: str
    latitude: float | None
    longitude: float | None
    pricePerNightCents: int
    maxGuests: int
    photoUrls: list[str]
    amenities: list[str]
    checkInTime: str
    checkOutTime: str
    status: ListingStatus


class SearchResult(BaseModel):
    id: str
    name: str
    city: str
    state: str
    zipCode: str
    latitude: float | None
    longitude: float | None
    distanceMiles: float | None
    photoUrls: list[str]
    pricePerNightCents: int
    maxGuests: int
    amenities: list[str]
    checkInTime: str
    checkOutTime: str
    averageRating: float
    reviewCount: int


class BookingInput(RequestBody):
    listingId: str
    checkIn: date
    checkOut: date
    guests: int = Field(gt=0)

class BookingOut(BaseModel):
    id: str
    listingId: str
    listingName: str | None
    listingPhotoUrl: str | None
    customerId: str
    checkIn: date
    checkOut: date
    guests: int
    totalCostCents: int
    status: BookingStatus


class ReviewInput(RequestBody):
    rating: int = Field(ge=1, le=5)
    comment: str | None = None


class ReviewOut(BaseModel):
    id: str
    bookingId: str
    listingId: str
    customerId: str
    rating: int
    comment: str | None


class AnalyticsOut(BaseModel):
    periodDays: int
    totalListings: int
    totalBookings: int
    bookingsByZipCode: list[dict[str, int | str]]
