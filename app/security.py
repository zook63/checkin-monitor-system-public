import hashlib
import hmac
from datetime import datetime, timedelta, timezone
from typing import Optional, Union

import bcrypt
import jwt

from .config import settings


# ---- Passwords ----
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except (ValueError, TypeError):
        return False


# ---- Session JWTs ----
def _create_token(
    subject: Union[int, str], role: str, token_type: str, expires_delta: timedelta
) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(subject),
        "role": role,
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def create_access_token(subject: Union[int, str], role: str) -> str:
    return _create_token(
        subject, role, "access", timedelta(minutes=settings.access_token_expire_minutes)
    )


def create_refresh_token(subject: Union[int, str], role: str) -> str:
    return _create_token(
        subject, role, "refresh", timedelta(days=settings.refresh_token_expire_days)
    )


def decode_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except jwt.PyJWTError:
        return None


# ---- Short-lived signed stream token (live video) ----
def create_stream_token(parent_id: int, camera_id: int, child_id: int) -> dict:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=settings.stream_token_expire_minutes)
    payload = {
        "sub": str(parent_id),
        "cam": camera_id,
        "child": child_id,
        "type": "stream",
        "iat": now,
        "exp": expires,
    }
    token = jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)
    return {"token": token, "expires_at": expires}
