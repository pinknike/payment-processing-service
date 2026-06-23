
from collections.abc import AsyncIterator

from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.core.security import verify_api_key
from app.db.session import get_session
from app.services.payment_service import PaymentService


async def get_db_session() -> AsyncIterator[AsyncSession]:
    async for session in get_session():
        yield session


def get_app_settings() -> Settings:
    return get_settings()


def require_api_key(
    x_api_key: str = Header(alias="X-API-Key"),
    settings: Settings = Depends(get_app_settings),
) -> None:
    verify_api_key(x_api_key, settings)


def get_payment_service(
    session: AsyncSession = Depends(get_db_session),
) -> PaymentService:
    return PaymentService(session)
