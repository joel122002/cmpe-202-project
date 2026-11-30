from sqlalchemy.orm import Session

from ..models import HostProfile
from ..schemas import HostProfileInput, WEEKDAYS


def to_dict(profile: HostProfile | None) -> dict:
    return {
        "contactEmail": profile.contact_email if profile else "",
        "phone": profile.phone if profile else "",
        "timezone": profile.timezone if profile else "UTC",
        "weeklyAvailability": profile.weekly_availability if profile else dict.fromkeys(WEEKDAYS),
    }


def get_profile(db: Session, host_id: str) -> HostProfile | None:
    return db.get(HostProfile, host_id)


def save_profile(db: Session, host_id: str, data: HostProfileInput) -> HostProfile:
    profile = get_profile(db, host_id)
    if profile is None:
        profile = HostProfile(host_id=host_id)
        db.add(profile)
    profile.contact_email = str(data.contactEmail)
    profile.phone = data.phone
    profile.timezone = data.timezone
    profile.weekly_availability = data.model_dump()["weeklyAvailability"]
    db.commit()
    db.refresh(profile)
    return profile
