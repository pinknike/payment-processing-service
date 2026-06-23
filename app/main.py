from fastapi import FastAPI

from app.config import get_settings
from app.core.logging import configure_logging


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()

    return FastAPI(
        title=settings.app_name,
        version="0.1.0",
    )


app = create_app()
