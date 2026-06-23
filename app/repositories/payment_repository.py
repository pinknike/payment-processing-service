from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import Currency, PaymentStatus
from app.models.payment import Payment


class PaymentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, payment_id: UUID) -> Payment | None:
        return await self._session.get(Payment, payment_id)

    async def get_by_idempotency_key(self, idempotency_key: str) -> Payment | None:
        stmt = select(Payment).where(Payment.idempotency_key == idempotency_key)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(
        self,
        amount: Decimal,
        currency: Currency,
        description: str | None,
        payment_metadata: dict[str, Any],
        webhook_url: str,
        idempotency_key: str,
    ) -> Payment:
        payment = Payment(
            amount=amount,
            currency=currency,
            description=description,
            payment_metadata=payment_metadata,
            webhook_url=webhook_url,
            idempotency_key=idempotency_key,
        )
        self._session.add(payment)
        await self._session.flush()
        await self._session.refresh(payment)
        return payment

    async def update_status(
        self,
        payment_id: UUID,
        status: PaymentStatus,
        processed_at: datetime | None = None,
    ) -> Payment | None:
        payment = await self.get_by_id(payment_id)
        if payment is None:
            return None

        payment.status = status
        payment.processed_at = processed_at
        await self._session.flush()
        await self._session.refresh(payment)
        return payment

    async def mark_processed_if_pending(
        self,
        payment_id: UUID,
        status: PaymentStatus,
        processed_at: datetime,
    ) -> Payment | None:
        stmt = (
            update(Payment)
            .where(Payment.id == payment_id, Payment.status == PaymentStatus.PENDING)
            .values(status=status, processed_at=processed_at)
            .returning(Payment)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()
