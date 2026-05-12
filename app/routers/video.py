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


@router.post("/live/{camera_id}/access", response_model=StreamAccessResponse)
def request_live_access(
    camera_id: int,
    request: Request,
    session: Session = Depends(get_session),
    user: User = Depends(require_role(ROLE_PARENT)),
):
    ip, agent = _client(request)
    camera = session.get(Camera, camera_id)
    if camera is None:
        log_access(
            session, parent_id=user.id, child_id=None, camera_id=camera_id,
            action="live.view", result="not_found", ip_address=ip, user_agent=agent,
        )
        raise HTTPException(status_code=404, detail="Camera not found")

    child_id = authorized_child_for_camera(session, user.id, camera_id)
    if child_id is None:
        log_access(
            session, parent_id=user.id, child_id=None, camera_id=camera_id,
            action="live.view", result="denied", ip_address=ip, user_agent=agent,
        )
        raise HTTPException(
            status_code=403, detail="You are not authorized to view this camera"
        )

    if camera.status != CAMERA_ACTIVE:
        log_access(
            session, parent_id=user.id, child_id=child_id, camera_id=camera_id,
            action="live.view", result="unavailable", ip_address=ip, user_agent=agent,
        )
        raise HTTPException(
            status_code=409, detail=f"Camera is currently {camera.status}"
        )

    token = create_stream_token(user.id, camera_id, child_id)
    log_access(
        session, parent_id=user.id, child_id=child_id, camera_id=camera_id,
        action="live.view", result="granted", ip_address=ip, user_agent=agent,
    )
    return StreamAccessResponse(
        camera_id=camera_id,
        child_id=child_id,
        stream_token=token["token"],
        expires_at=token["expires_at"],
    )


@router.get("/recordings", response_model=list[RecordingRead])
def my_recordings(
    child_id: Optional[int] = None,
    session: Session = Depends(get_session),
    user: User = Depends(require_role(ROLE_PARENT)),
):
    if child_id is not None and not parent_owns_child(session, user.id, child_id):
        raise HTTPException(status_code=403, detail="Not your child")
    return recordings_for_parent(session, user.id, child_id)


@router.post(
    "/recordings/{recording_id}/access", response_model=RecordingAccessResponse
)
def request_recording_access(
    recording_id: int,
    request: Request,
    session: Session = Depends(get_session),
    user: User = Depends(require_role(ROLE_PARENT)),
):
    ip, agent = _client(request)
    recording = session.get(Recording, recording_id)
    if recording is None:
        raise HTTPException(status_code=404, detail="Recording not found")
    if not parent_owns_child(session, user.id, recording.child_id):
        log_access(
            session, parent_id=user.id, child_id=recording.child_id,
            camera_id=recording.camera_id, action="recording.view", result="denied",
            ip_address=ip, user_agent=agent,
        )
        raise HTTPException(
            status_code=403, detail="You are not authorized to view this recording"
        )
    signed = sign_recording_url(recording_id)
    log_access(
        session, parent_id=user.id, child_id=recording.child_id,
        camera_id=recording.camera_id, action="recording.view", result="granted",
        ip_address=ip, user_agent=agent,
    )
    return RecordingAccessResponse(
        recording_id=recording_id, url=signed["url"], expires_at=signed["expires_at"]
    )
