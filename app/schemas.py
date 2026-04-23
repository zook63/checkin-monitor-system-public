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
