import asyncio
import logging
import random
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import PaymentStatus
from app.repositories.payment_repository import PaymentRepository
from app.services.webhook_service import WebhookService

logger = logging.getLogger(__name__)


class PaymentProcessor:
    def __init__(
        self,
        session: AsyncSession,
        webhook_service: WebhookService,
    ) -> None:
        self._session = session
        self._payments = PaymentRepository(session)
        self._webhook_service = webhook_service

    async def process_payment(self, payment_id: UUID) -> None:
        payment = await self._payments.get_by_id(payment_id)
        if payment is None:
            logger.warning("Payment %s not found", payment_id)
            return

        if payment.status != PaymentStatus.PENDING:
            logger.info("Payment %s has already been processed", payment_id)
            return

        await asyncio.sleep(random.uniform(2, 5))

        result_status = (
            PaymentStatus.SUCCEEDED if random.random() < 0.9 else PaymentStatus.FAILED
        )
        processed_at = datetime.now(UTC)

        try:
            processed_payment = await self._payments.mark_processed_if_pending(
                payment_id=payment_id,
                status=result_status,
                processed_at=processed_at,
            )
            await self._session.commit()
        except Exception:
            await self._session.rollback()
            logger.exception("Failed to update payment %s status", payment_id)
            raise

        if processed_payment is None:
            logger.info("Payment %s has already been processed by another consumer", payment_id)
            return

        await self._webhook_service.send_payment_result(
            webhook_url=processed_payment.webhook_url,
            payment_id=processed_payment.id,
            status=result_status,
            amount=processed_payment.amount,
            currency=processed_payment.currency,
            processed_at=processed_at,
        )
