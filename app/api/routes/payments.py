from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, status

from app.api.deps import get_payment_service
from app.core.security import verify_api_key
from app.schemas.payment import PaymentAccepted, PaymentCreate, PaymentDetail
from app.services.payment_service import PaymentService

router = APIRouter(
    prefix="/api/v1/payments",
    tags=["payments"],
    dependencies=[Depends(verify_api_key)],
)


@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=PaymentAccepted)
async def create_payment(
    data: PaymentCreate,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
    service: Annotated[PaymentService, Depends(get_payment_service)],
) -> PaymentAccepted:
    return await service.create_payment(data=data, idempotency_key=idempotency_key)


@router.get("/{payment_id}", response_model=PaymentDetail)
async def get_payment(
    payment_id: UUID,
    service: Annotated[PaymentService, Depends(get_payment_service)],
) -> PaymentDetail:
    return await service.get_payment(payment_id)
