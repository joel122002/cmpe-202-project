from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import require_role
from ..models import Booking, Listing, Role, User
from ..modules import hosts
from ..modules import bookings
from ..schemas import HostProfileInput

router = APIRouter(prefix="/hosts/me", tags=["hosts"])


@router.get("/bookings", response_model=dict)
def list_bookings(host: User = Depends(require_role(Role.HOST)), db: Session = Depends(get_db)):
    rows = db.execute(
        select(Booking, Listing)
        .join(Listing, Listing.id == Booking.listing_id)
        .where(Listing.host_id == host.id)
        .order_by(Booking.check_in, Booking.id)
    ).all()
    return {"data": [bookings.to_dict(booking, listing) for booking, listing in rows], "error": None}


@router.get("/profile", response_model=dict)
def get_profile(host: User = Depends(require_role(Role.HOST)), db: Session = Depends(get_db)):
    return {"data": hosts.to_dict(hosts.get_profile(db, host.id)), "error": None}


@router.put("/profile", response_model=dict)
def save_profile(data: HostProfileInput, host: User = Depends(require_role(Role.HOST)), db: Session = Depends(get_db)):
    return {"data": hosts.to_dict(hosts.save_profile(db, host.id, data)), "error": None}
