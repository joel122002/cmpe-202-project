from uuid import UUID

from fastapi import APIRouter, Depends, File, Response, UploadFile

from ..deps import require_role
from ..models import Role, User
from ..modules import photos

router = APIRouter(tags=["photos"])


@router.post("/hosts/me/photos", response_model=dict, status_code=201)
def upload(photo: UploadFile = File(...), host: User = Depends(require_role(Role.HOST))):
    return {"data": {"url": photos.upload(host.id, photo)}, "error": None}


@router.get("/photos/{host_id}/{photo_id}.jpg")
def get_photo(host_id: UUID, photo_id: UUID):
    return Response(photos.read(host_id, photo_id), media_type="image/jpeg", headers={
        "Cache-Control": "public, max-age=86400, immutable",
        "X-Content-Type-Options": "nosniff",
    })
