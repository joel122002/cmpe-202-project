from datetime import date
from math import asin, cos, radians, sin, sqrt

from ..errors import APIError


def nights(check_in: date, check_out: date) -> int:
    count = (check_out - check_in).days
    if count < 1:
        raise APIError(400, "BOOKING_DATE_INVALID", "Check-out must be after check-in")
    if count > 14:
        raise APIError(400, "BOOKING_TOO_LONG", "Stay cannot exceed 14 nights")
    return count


def overlaps(existing_check_in: date, existing_check_out: date, new_check_in: date, new_check_out: date) -> bool:
    return existing_check_in < new_check_out and existing_check_out > new_check_in


def distance_miles(latitude: float, longitude: float, other_latitude: float, other_longitude: float) -> float:
    earth_radius_miles = 3958.8
    latitude_delta = radians(other_latitude - latitude)
    longitude_delta = radians(other_longitude - longitude)
    value = sin(latitude_delta / 2) ** 2 + cos(radians(latitude)) * cos(radians(other_latitude)) * sin(longitude_delta / 2) ** 2
    return 2 * earth_radius_miles * asin(sqrt(value))
