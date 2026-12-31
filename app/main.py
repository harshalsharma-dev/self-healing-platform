from fastapi import FastAPI

from app.api.v1.router import api_router
from app.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Platform for CI failure investigation, "
        "patch validation and repair verification."
    ),
)

app.include_router(
    api_router,
    prefix=settings.api_v1_prefix,
)


@app.get("/", tags=["Root"])
def root() -> dict[str, str]:
    return {
        "message": "Welcome to Self-Healing Platform",
        "version": settings.app_version,
    }
