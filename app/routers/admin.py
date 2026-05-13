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
