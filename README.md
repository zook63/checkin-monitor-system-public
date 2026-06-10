# Parent Monitoring — Video Backend

A **dedicated** FastAPI service for the parent camera-monitoring feature, kept
separate from the main check-in backend because video has different security,
authorization, and streaming requirements.

> Core rule: a parent may only ever access live or recorded video for a child
> they are linked to, through a camera mapped to that child. Every access
> attempt — granted or denied — is written to an audit log.

## Stack

- **FastAPI** + **SQLModel** (SQLite by default; swap `DATABASE_URL` for RDS/MySQL)
- **PyJWT** — session tokens **and** short-lived signed stream tokens
- **HMAC-signed, expiring URLs** for recorded clips (no permanent public links)
- **bcrypt** password hashing
- **pytest** test suite focused on the authorization rules

> Streaming is represented by signed tokens/URLs only — wiring to AWS Kinesis
> Video Streams / WebRTC and the on-prem camera relay is out of scope here.

## Layout

```
app/
  main.py        app + lifespan (tables + demo seed)
  config.py      settings (token + URL expiry, signing secrets)
  models.py      User, Child, ParentChild, Camera, CameraChild, Recording, VideoAccessLog
  schemas.py     request/response models
  security.py    passwords, JWTs, stream tokens, signed recording URLs
  services.py    parent->child->camera authorization + audit logging
  deps.py        get_current_user, require_role
  seed.py        demo graph
  routers/
    auth.py      login, me
    video.py     parent-facing: children, cameras, live access, recordings
    admin.py     employer/admin: manage parents/children/cameras/mappings, view logs
tests/           pytest suite (auth, video access, recordings, admin)
```

## Roles

- **parent** — views only their own child's video
- **admin** — manages parents, children, cameras, mappings; reviews access logs

## Key endpoints

| Area  | Endpoint | Notes |
| ----- | -------- | ----- |
| Auth  | `POST /auth/login`, `GET /auth/me` | JWT |
| Parent | `GET /video/children` | only the parent's own children |
| Parent | `GET /video/children/{id}/cameras` | 403 if not their child |
| Parent | `POST /video/live/{camera_id}/access` | 200 + signed stream token / 403 denied / 409 unavailable / 404 |
| Parent | `GET /video/recordings`, `POST /video/recordings/{id}/access` | signed, expiring URL |
| Admin | `GET/POST/DELETE /admin/parents` | manage parent accounts |
| Admin | `GET/POST/PATCH/DELETE /admin/children` `/admin/cameras` | manage records |
| Admin | `POST/DELETE /admin/parents/{pid}/children/{cid}` | link / unlink parent↔child |
| Admin | `POST/DELETE /admin/cameras/{cam}/children/{cid}` | link / unlink camera↔child |
| Admin | `GET /admin/access-logs` | video access audit log |

## Getting started

```bash
cd checkin-video-backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload      # docs at http://127.0.0.1:8000/docs
pytest
```

Demo accounts (all password `password`): `morgan` (admin), `jenny` and `david`
(parents). Jenny → Mia & Leo; David → Sophia. Each parent only sees cameras
mapped to their own child.
