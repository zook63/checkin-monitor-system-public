from datetime import datetime, timedelta

from sqlmodel import Session, select

from .database import engine
from .models import (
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
from .security import hash_password


def seed_demo() -> None:
    """Seed a small demo graph if the database is empty (all passwords 'password')."""
    with Session(engine) as session:
        if session.exec(select(User)).first() is not None:
            return

        admin = User(
            name="Morgan Reed",
            username="morgan",
            password_hash=hash_password("password"),
            role=ROLE_ADMIN,
        )
        jenny = User(
            name="Jenny Wong",
            username="jenny",
            password_hash=hash_password("password"),
            role=ROLE_PARENT,
        )
        david = User(
            name="David Lee",
            username="david",
            password_hash=hash_password("password"),
            role=ROLE_PARENT,
        )
        session.add_all([admin, jenny, david])
        session.commit()

        mia = Child(first_name="Mia", last_name="Wong")
        leo = Child(first_name="Leo", last_name="Wong")
        sophia = Child(first_name="Sophia", last_name="Lee")
        session.add_all([mia, leo, sophia])
        session.commit()

        session.add_all(
            [
                ParentChild(parent_id=jenny.id, child_id=mia.id, relationship_type="Mother"),
                ParentChild(parent_id=jenny.id, child_id=leo.id, relationship_type="Mother"),
                ParentChild(parent_id=david.id, child_id=sophia.id, relationship_type="Father"),
            ]
        )

        room_a = Camera(name="Room A — Toddlers", location="Ground floor", status=CAMERA_ACTIVE, stream_source="local-nvr-01")
        room_b = Camera(name="Room B — Preschool", location="Ground floor", status=CAMERA_ACTIVE, stream_source="local-nvr-02")
        playground = Camera(name="Outdoor Playground", location="Courtyard", status=CAMERA_MAINTENANCE, stream_source="local-nvr-03")
        session.add_all([room_a, room_b, playground])
        session.commit()

        session.add_all(
            [
                CameraChild(camera_id=room_a.id, child_id=mia.id),
                CameraChild(camera_id=playground.id, child_id=mia.id),
                CameraChild(camera_id=room_b.id, child_id=leo.id),
                CameraChild(camera_id=room_b.id, child_id=sophia.id),
            ]
        )

        now = datetime.utcnow()
        session.add_all(
            [
                Recording(
                    camera_id=room_a.id, child_id=mia.id,
                    storage_path="s3://recordings/rec-1.mp4",
                    start_time=now - timedelta(hours=26), end_time=now - timedelta(hours=25),
                    retention_expire_at=now + timedelta(days=29),
                ),
                Recording(
                    camera_id=room_b.id, child_id=sophia.id,
                    storage_path="s3://recordings/rec-2.mp4",
                    start_time=now - timedelta(hours=9), end_time=now - timedelta(hours=8),
                    retention_expire_at=now + timedelta(days=29),
                ),
            ]
        )
        session.commit()
