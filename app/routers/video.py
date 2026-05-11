from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlmodel import Session

from ..database import get_session
from ..deps import require_role
from ..models import CAMERA_ACTIVE, ROLE_PARENT, Camera, Recording, User
from ..schemas import (
    CameraRead,
    ChildRead,
    RecordingAccessResponse,
    RecordingRead,
    StreamAccessResponse,
)
from ..security import create_stream_token, sign_recording_url
from ..services import (
    authorized_child_for_camera,
    cameras_for_child,
    children_for_parent,
    log_access,
    parent_owns_child,
    recordings_for_parent,
)

router = APIRouter(prefix="/video", tags=["video (parent)"])


def _client(request: Request) -> tuple[Optional[str], Optional[str]]:
    ip = request.client.host if request.client else None
    return ip, request.headers.get("user-agent")


@router.get("/children", response_model=list[ChildRead])
def my_children(
    session: Session = Depends(get_session),
    user: User = Depends(require_role(ROLE_PARENT)),
):
    return children_for_parent(session, user.id)


@router.get("/children/{child_id}/cameras", response_model=list[CameraRead])
def cameras_for_my_child(
    child_id: int,
    session: Session = Depends(get_session),
    user: User = Depends(require_role(ROLE_PARENT)),
):
    if not parent_owns_child(session, user.id, child_id):
        raise HTTPException(status_code=403, detail="Not your child")
    return cameras_for_child(session, child_id)
