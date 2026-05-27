from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.database import get_session
from app.main import app
from app.models import (
    CAMERA_ACTIVE,
    CAMERA_MAINTENANCE,
    ROLE_ADMIN,
    ROLE_PARENT,
    Camera,
    CameraChild,
    Child,
    ParentChild,
    Recording,
    User,
)
from app.security import create_access_token, hash_password


@pytest.fixture(name="session")
def session_fixture():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture(name="client")
def client_fixture(session):
    app.dependency_overrides[get_session] = lambda: session
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def auth_headers(user) -> dict:
    return {"Authorization": f"Bearer {create_access_token(user.id, user.role)}"}


@pytest.fixture
def graph(session):
    """Build a known authorization graph and return its entities.

    jenny -> mia ; cameras: room_a(active, mia), playground(maintenance, mia)
    david -> sophia ; camera: room_b(active, sophia)
    A recording exists for mia on room_a.
    """
    admin = User(name="Admin", username="morgan", password_hash=hash_password("password"), role=ROLE_ADMIN)
    jenny = User(name="Jenny", username="jenny", password_hash=hash_password("password"), role=ROLE_PARENT)
    david = User(name="David", username="david", password_hash=hash_password("password"), role=ROLE_PARENT)
    session.add_all([admin, jenny, david])
    session.commit()

    mia = Child(first_name="Mia", last_name="Wong")
    sophia = Child(first_name="Sophia", last_name="Lee")
    session.add_all([mia, sophia])
    session.commit()

    session.add_all(
        [
            ParentChild(parent_id=jenny.id, child_id=mia.id),
            ParentChild(parent_id=david.id, child_id=sophia.id),
        ]
    )

    room_a = Camera(name="Room A", status=CAMERA_ACTIVE, stream_source="nvr-1")
    playground = Camera(name="Playground", status=CAMERA_MAINTENANCE, stream_source="nvr-3")
    room_b = Camera(name="Room B", status=CAMERA_ACTIVE, stream_source="nvr-2")
    session.add_all([room_a, playground, room_b])
    session.commit()

    session.add_all(
        [
            CameraChild(camera_id=room_a.id, child_id=mia.id),
            CameraChild(camera_id=playground.id, child_id=mia.id),
            CameraChild(camera_id=room_b.id, child_id=sophia.id),
        ]
    )

    from datetime import datetime, timedelta

    rec = Recording(
        camera_id=room_a.id, child_id=mia.id, storage_path="s3://r/1.mp4",
        start_time=datetime.utcnow() - timedelta(hours=2),
        end_time=datetime.utcnow() - timedelta(hours=1),
    )
    session.add(rec)
    session.commit()
    for obj in (admin, jenny, david, mia, sophia, room_a, playground, room_b, rec):
        session.refresh(obj)

    return SimpleNamespace(
        admin=admin, jenny=jenny, david=david, mia=mia, sophia=sophia,
        room_a=room_a, playground=playground, room_b=room_b, rec=rec,
    )
