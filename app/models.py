from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel

# Roles. Parents view their own child's video; admins manage everything.
ROLE_PARENT = "parent"
ROLE_ADMIN = "admin"
ROLES = {ROLE_PARENT, ROLE_ADMIN}

# Camera operational states.
CAMERA_ACTIVE = "active"
CAMERA_MAINTENANCE = "maintenance"
CAMERA_INACTIVE = "inactive"
CAMERA_STATUSES = {CAMERA_ACTIVE, CAMERA_MAINTENANCE, CAMERA_INACTIVE}


def _utcnow() -> datetime:
    return datetime.utcnow()


class User(SQLModel, table=True):
    """A login account — either a parent or an admin (employer)."""

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    username: str = Field(index=True, unique=True)
    password_hash: str
    role: str = Field(default=ROLE_PARENT)
    status: str = Field(default="active")
    created_at: datetime = Field(default_factory=_utcnow)


class Child(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    first_name: str
    last_name: str
    status: str = Field(default="active")
    created_at: datetime = Field(default_factory=_utcnow)


class ParentChild(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    parent_id: int = Field(foreign_key="user.id", index=True)
    child_id: int = Field(foreign_key="child.id", index=True)
    relationship_type: str = "Guardian"
    status: str = Field(default="active")
    created_at: datetime = Field(default_factory=_utcnow)


class Camera(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    location: Optional[str] = None
    status: str = Field(default=CAMERA_ACTIVE)
    stream_source: Optional[str] = None
    created_at: datetime = Field(default_factory=_utcnow)


class CameraChild(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    camera_id: int = Field(foreign_key="camera.id", index=True)
    child_id: int = Field(foreign_key="child.id", index=True)
    status: str = Field(default="active")
    created_at: datetime = Field(default_factory=_utcnow)


class Recording(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    camera_id: int = Field(foreign_key="camera.id", index=True)
    child_id: int = Field(foreign_key="child.id", index=True)
    storage_path: str
    start_time: datetime
    end_time: datetime
    retention_expire_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=_utcnow)


class VideoAccessLog(SQLModel, table=True):
    """Audit record written for every video access attempt (granted or denied)."""

    id: Optional[int] = Field(default=None, primary_key=True)
    parent_id: Optional[int] = Field(default=None, foreign_key="user.id", index=True)
    child_id: Optional[int] = Field(default=None, foreign_key="child.id")
    camera_id: Optional[int] = Field(default=None, foreign_key="camera.id")
    action: str
    result: str
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    created_at: datetime = Field(default_factory=_utcnow)
