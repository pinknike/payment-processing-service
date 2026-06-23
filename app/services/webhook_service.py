import asyncio
import logging
from datetime import datetime
from decimal import Decimal
from uuid import UUID

import httpx

from app.core.enums import Currency, PaymentStatus

logger = logging.getLogger(__name__)


class WebhookService:
    def __init__(
        self,
        timeout_seconds: float,
        retry_attempts: int,
        retry_base_delay_seconds: float,
    ) -> None:
        self._timeout_seconds = timeout_seconds
        self._retry_attempts = retry_attempts
        self._retry_base_delay_seconds = retry_base_delay_seconds

    async def send_payment_result(
        self,
        webhook_url: str,
        payment_id: UUID,
        status: PaymentStatus,
        amount: Decimal,
        currency: Currency,
        processed_at: datetime | None,
    ) -> None:
        payload = {
            "payment_id": str(payment_id),
            "status": status.value,
            "amount": str(amount),
            "currency": currency.value,
            "processed_at": processed_at.isoformat() if processed_at is not None else None,
        }
        last_error: Exception | None = None

        async with httpx.AsyncClient(timeout=self._timeout_seconds) as client:
            for attempt in range(1, self._retry_attempts + 1):
                try:
                    response = await client.post(webhook_url, json=payload)
                    response.raise_for_status()
                    return
                except Exception as error:
                    last_error = error
                    if attempt >= self._retry_attempts:
                        break

                    delay = self._retry_base_delay_seconds * (2 ** (attempt - 1))
                    await asyncio.sleep(delay)

        logger.error(
            "Failed to send payment result webhook after %s attempts: %s",
            self._retry_attempts,
            last_error,
        )
