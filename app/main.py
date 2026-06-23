from fastapi import FastAPI

from app.api.routes import payments_router
from app.config import get_settings
from app.core.logging import configure_logging


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
    )
    app.include_router(payments_router)
    return app


app = create_app()
