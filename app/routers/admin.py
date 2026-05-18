from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from ..database import get_session
from ..deps import require_role
from ..models import (
    CAMERA_STATUSES,
    ROLE_ADMIN,
    ROLE_PARENT,
    Camera,
    CameraChild,
    Child,
    ParentChild,
    Recording,
    User,
    VideoAccessLog,
)
from ..schemas import (
    AccessLogRead,
    CameraCreate,
    CameraRead,
    CameraUpdate,
    ChildCreate,
    ChildRead,
    ChildUpdate,
    ParentCreate,
    RecordingCreate,
    RecordingRead,
    UserRead,
)
from ..security import hash_password

router = APIRouter(
    prefix="/admin", tags=["admin"], dependencies=[Depends(require_role(ROLE_ADMIN))]
)


# ---- Parents ----
@router.get("/parents", response_model=list[UserRead])
def list_parents(session: Session = Depends(get_session)):
    return session.exec(select(User).where(User.role == ROLE_PARENT)).all()


@router.post("/parents", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_parent(data: ParentCreate, session: Session = Depends(get_session)):
    username = data.username.strip().lower()
    if session.exec(select(User).where(User.username == username)).first():
        raise HTTPException(status_code=409, detail="Username already exists")
    parent = User(
        name=data.name,
        username=username,
        password_hash=hash_password(data.password),
        role=ROLE_PARENT,
    )
    session.add(parent)
    session.commit()
    session.refresh(parent)
    return parent


@router.delete("/parents/{parent_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_parent(parent_id: int, session: Session = Depends(get_session)):
    parent = session.get(User, parent_id)
    if parent is None or parent.role != ROLE_PARENT:
        raise HTTPException(status_code=404, detail="Parent not found")
    for link in session.exec(
        select(ParentChild).where(ParentChild.parent_id == parent_id)
    ).all():
        session.delete(link)
    session.delete(parent)
    session.commit()


# ---- Children ----
@router.get("/children", response_model=list[ChildRead])
def list_children(session: Session = Depends(get_session)):
    return session.exec(select(Child)).all()


@router.post("/children", response_model=ChildRead, status_code=status.HTTP_201_CREATED)
def create_child(data: ChildCreate, session: Session = Depends(get_session)):
    child = Child(
        first_name=data.first_name, last_name=data.last_name, status=data.status
    )
    session.add(child)
    session.commit()
    session.refresh(child)
    return child


@router.patch("/children/{child_id}", response_model=ChildRead)
def update_child(
    child_id: int, data: ChildUpdate, session: Session = Depends(get_session)
):
    child = session.get(Child, child_id)
    if child is None:
        raise HTTPException(status_code=404, detail="Child not found")
    if data.first_name is not None:
        child.first_name = data.first_name
    if data.last_name is not None:
        child.last_name = data.last_name
    if data.status is not None:
        child.status = data.status
    session.add(child)
    session.commit()
    session.refresh(child)
    return child


@router.delete("/children/{child_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_child(child_id: int, session: Session = Depends(get_session)):
    child = session.get(Child, child_id)
    if child is None:
        raise HTTPException(status_code=404, detail="Child not found")
    for link in session.exec(
        select(ParentChild).where(ParentChild.child_id == child_id)
    ).all():
        session.delete(link)
    for link in session.exec(
        select(CameraChild).where(CameraChild.child_id == child_id)
    ).all():
        session.delete(link)
    session.delete(child)
    session.commit()


# ---- Cameras ----
@router.get("/cameras", response_model=list[CameraRead])
def list_cameras(session: Session = Depends(get_session)):
    return session.exec(select(Camera)).all()


@router.post("/cameras", response_model=CameraRead, status_code=status.HTTP_201_CREATED)
def create_camera(data: CameraCreate, session: Session = Depends(get_session)):
    if data.status not in CAMERA_STATUSES:
        raise HTTPException(status_code=422, detail=f"Invalid status: {data.status}")
    camera = Camera(
        name=data.name,
        location=data.location,
        status=data.status,
        stream_source=data.stream_source,
    )
    session.add(camera)
    session.commit()
    session.refresh(camera)
    return camera


@router.patch("/cameras/{camera_id}", response_model=CameraRead)
def update_camera(
    camera_id: int, data: CameraUpdate, session: Session = Depends(get_session)
):
    camera = session.get(Camera, camera_id)
    if camera is None:
        raise HTTPException(status_code=404, detail="Camera not found")
    if data.status is not None and data.status not in CAMERA_STATUSES:
        raise HTTPException(status_code=422, detail=f"Invalid status: {data.status}")
    for field in ("name", "location", "status", "stream_source"):
        value = getattr(data, field)
        if value is not None:
            setattr(camera, field, value)
    session.add(camera)
    session.commit()
    session.refresh(camera)
    return camera


@router.delete("/cameras/{camera_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_camera(camera_id: int, session: Session = Depends(get_session)):
    camera = session.get(Camera, camera_id)
    if camera is None:
        raise HTTPException(status_code=404, detail="Camera not found")
    for link in session.exec(
        select(CameraChild).where(CameraChild.camera_id == camera_id)
    ).all():
        session.delete(link)
    session.delete(camera)
    session.commit()


# ---- Mappings ----
def _require(session: Session, model, obj_id: int, label: str):
    obj = session.get(model, obj_id)
    if obj is None:
        raise HTTPException(status_code=404, detail=f"{label} not found")
    return obj


@router.post(
    "/parents/{parent_id}/children/{child_id}", status_code=status.HTTP_204_NO_CONTENT
)
def link_parent_child(
    parent_id: int, child_id: int, session: Session = Depends(get_session)
):
    _require(session, User, parent_id, "Parent")
    _require(session, Child, child_id, "Child")
    exists = session.exec(
        select(ParentChild).where(
            ParentChild.parent_id == parent_id, ParentChild.child_id == child_id
        )
    ).first()
    if exists is None:
        session.add(ParentChild(parent_id=parent_id, child_id=child_id))
        session.commit()


@router.delete(
    "/parents/{parent_id}/children/{child_id}", status_code=status.HTTP_204_NO_CONTENT
)
def unlink_parent_child(
    parent_id: int, child_id: int, session: Session = Depends(get_session)
):
    for link in session.exec(
        select(ParentChild).where(
            ParentChild.parent_id == parent_id, ParentChild.child_id == child_id
        )
    ).all():
        session.delete(link)
    session.commit()


@router.post(
    "/cameras/{camera_id}/children/{child_id}", status_code=status.HTTP_204_NO_CONTENT
)
def link_camera_child(
    camera_id: int, child_id: int, session: Session = Depends(get_session)
):
    _require(session, Camera, camera_id, "Camera")
    _require(session, Child, child_id, "Child")
    exists = session.exec(
        select(CameraChild).where(
            CameraChild.camera_id == camera_id, CameraChild.child_id == child_id
        )
    ).first()
    if exists is None:
        session.add(CameraChild(camera_id=camera_id, child_id=child_id))
        session.commit()


@router.delete(
    "/cameras/{camera_id}/children/{child_id}", status_code=status.HTTP_204_NO_CONTENT
)
def unlink_camera_child(
    camera_id: int, child_id: int, session: Session = Depends(get_session)
):
    for link in session.exec(
        select(CameraChild).where(
            CameraChild.camera_id == camera_id, CameraChild.child_id == child_id
        )
    ).all():
        session.delete(link)
    session.commit()


# ---- Recordings ----
@router.get("/recordings", response_model=list[RecordingRead])
def list_recordings(session: Session = Depends(get_session)):
    return session.exec(select(Recording)).all()


@router.post(
    "/recordings", response_model=RecordingRead, status_code=status.HTTP_201_CREATED
)
def create_recording(data: RecordingCreate, session: Session = Depends(get_session)):
    recording = Recording(
        camera_id=data.camera_id,
        child_id=data.child_id,
        storage_path=data.storage_path,
        start_time=data.start_time,
        end_time=data.end_time,
        retention_expire_at=data.retention_expire_at,
    )
    session.add(recording)
    session.commit()
    session.refresh(recording)
    return recording


# ---- Access logs ----
@router.get("/access-logs", response_model=list[AccessLogRead])
def list_access_logs(limit: int = 100, session: Session = Depends(get_session)):
    stmt = select(VideoAccessLog).order_by(VideoAccessLog.created_at.desc()).limit(limit)
    return session.exec(stmt).all()
