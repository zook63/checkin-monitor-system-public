"""Authorization and audit helpers.

The central rule of this service: a parent may only ever access video for a
child they are linked to, via a camera mapped to that child.
"""

from typing import Optional

from sqlmodel import Session, select

from .models import (
    Camera,
    CameraChild,
    Child,
    ParentChild,
    Recording,
    VideoAccessLog,
)


def child_ids_for_parent(session: Session, parent_id: int) -> set[int]:
    links = session.exec(
        select(ParentChild).where(
            ParentChild.parent_id == parent_id, ParentChild.status == "active"
        )
    ).all()
    return {link.child_id for link in links}


def children_for_parent(session: Session, parent_id: int) -> list[Child]:
    ids = child_ids_for_parent(session, parent_id)
    if not ids:
        return []
    return session.exec(select(Child).where(Child.id.in_(ids))).all()


def cameras_for_child(session: Session, child_id: int) -> list[Camera]:
    links = session.exec(
        select(CameraChild).where(
            CameraChild.child_id == child_id, CameraChild.status == "active"
        )
    ).all()
    cam_ids = {link.camera_id for link in links}
    if not cam_ids:
        return []
    return session.exec(select(Camera).where(Camera.id.in_(cam_ids))).all()
