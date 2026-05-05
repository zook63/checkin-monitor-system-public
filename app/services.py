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


def authorized_child_for_camera(
    session: Session, parent_id: int, camera_id: int
) -> Optional[int]:
    """Return one of the parent's child ids that this camera covers, else None."""
    parent_child_ids = child_ids_for_parent(session, parent_id)
    if not parent_child_ids:
        return None
    links = session.exec(
        select(CameraChild).where(
            CameraChild.camera_id == camera_id, CameraChild.status == "active"
        )
    ).all()
    for link in links:
        if link.child_id in parent_child_ids:
            return link.child_id
    return None


def parent_owns_child(session: Session, parent_id: int, child_id: int) -> bool:
    return child_id in child_ids_for_parent(session, parent_id)


def recordings_for_parent(
    session: Session, parent_id: int, child_id: Optional[int] = None
) -> list[Recording]:
    child_ids = child_ids_for_parent(session, parent_id)
    if not child_ids:
        return []
    stmt = select(Recording).where(Recording.child_id.in_(child_ids))
    if child_id is not None:
        stmt = stmt.where(Recording.child_id == child_id)
    return session.exec(stmt.order_by(Recording.start_time.desc())).all()


def log_access(
    session: Session,
    *,
    parent_id: Optional[int],
    child_id: Optional[int],
    camera_id: Optional[int],
    action: str,
    result: str,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> VideoAccessLog:
    entry = VideoAccessLog(
        parent_id=parent_id,
        child_id=child_id,
        camera_id=camera_id,
        action=action,
        result=result,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    session.add(entry)
    session.commit()
    session.refresh(entry)
    return entry
