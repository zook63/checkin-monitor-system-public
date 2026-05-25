from contextlib import asynccontextmanager

from fastapi import FastAPI

from .config import settings
from .database import init_db
from .routers import admin, auth, video
from .seed import seed_demo


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    if settings.seed_on_startup:
        seed_demo()
    yield


app = FastAPI(
    title="Parent Monitoring Video API",
    version="1.0.0",
    description=(
        "Dedicated video service for parent camera monitoring. Parents may only "
        "view live or recorded video for their own children; every access is logged."
    ),
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(video.router)
app.include_router(admin.router)


@app.get("/health", tags=["health"])
def health() -> dict:
    return {"status": "ok"}
