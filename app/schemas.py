from datetime import datetime
from typing import Optional

from pydantic import BaseModel


# ---- Auth ----
class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserRead(BaseModel):
    id: int
    name: str
    username: str
    role: str
    status: str

    model_config = {"from_attributes": True}


# ---- Children / cameras (read) ----
class ChildRead(BaseModel):
    id: int
    first_name: str
    last_name: str
    status: str

    model_config = {"from_attributes": True}


class CameraRead(BaseModel):
    id: int
    name: str
    location: Optional[str] = None
    status: str
    stream_source: Optional[str] = None

    model_config = {"from_attributes": True}


class RecordingRead(BaseModel):
    id: int
    camera_id: int
    child_id: int
    start_time: datetime
    end_time: datetime

    model_config = {"from_attributes": True}


# ---- Video access responses ----
class StreamAccessResponse(BaseModel):
    camera_id: int
    child_id: int
    stream_token: str
    expires_at: datetime
    protocol: str = "webrtc"


class RecordingAccessResponse(BaseModel):
    recording_id: int
    url: str
    expires_at: datetime


# ---- Admin: create/update ----
class ParentCreate(BaseModel):
    name: str
    username: str
    password: str


class ChildCreate(BaseModel):
    first_name: str
    last_name: str
    status: str = "active"


class ChildUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    status: Optional[str] = None


class CameraCreate(BaseModel):
    name: str
    location: Optional[str] = None
    status: str = "active"
    stream_source: Optional[str] = None


class CameraUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = None
    stream_source: Optional[str] = None


class RecordingCreate(BaseModel):
    camera_id: int
    child_id: int
    storage_path: str
    start_time: datetime
    end_time: datetime
    retention_expire_at: Optional[datetime] = None


class AccessLogRead(BaseModel):
    id: int
    parent_id: Optional[int] = None
    child_id: Optional[int] = None
    camera_id: Optional[int] = None
    action: str
    result: str
    created_at: datetime

    model_config = {"from_attributes": True}
