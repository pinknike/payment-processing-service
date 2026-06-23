from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.outbox_repository import OutboxRepository
from app.repositories.payment_repository import PaymentRepository
from app.schemas.payment import PaymentAccepted, PaymentCreate, PaymentDetail


class PaymentService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._payments = PaymentRepository(session)
        self._outbox = OutboxRepository(session)

    async def create_payment(
        self,
        *,
        data: PaymentCreate,
        idempotency_key: str,
    ) -> PaymentAccepted:
        try:
            async with self._session.begin():
                existing_payment = await self._payments.get_by_idempotency_key(idempotency_key)
                if existing_payment is not None:
                    response = PaymentAccepted.model_validate(existing_payment)
                else:
                    payment = await self._payments.create(
                        amount=data.amount,
                        currency=data.currency,
                        description=data.description,
                        payment_metadata=data.metadata,
                        webhook_url=str(data.webhook_url),
                        idempotency_key=idempotency_key,
                    )
                    await self._outbox.create(
                        event_type="payment.created",
                        payload={
                            "payment_id": str(payment.id),
                            "event_type": "payment.created",
                        },
                    )
                    response = PaymentAccepted.model_validate(payment)

            return response
        except IntegrityError:
            await self._session.rollback()
            existing_payment = await self._payments.get_by_idempotency_key(idempotency_key)
            if existing_payment is not None:
                return PaymentAccepted.model_validate(existing_payment)
            raise

    async def get_payment(self, payment_id: UUID) -> PaymentDetail:
        payment = await self._payments.get_by_id(payment_id)
        if payment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Payment not found",
            )

        return PaymentDetail.model_validate(payment)
