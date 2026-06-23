import logging
from uuid import UUID

from faststream import FastStream
from faststream.rabbit import RabbitBroker
from pydantic import BaseModel

from app.config import get_settings
from app.core.logging import configure_logging
from app.db.session import async_session_factory
from app.services.payment_processor import PaymentProcessor
from app.services.webhook_service import WebhookService

configure_logging()

settings = get_settings()
logger = logging.getLogger(__name__)

broker = RabbitBroker(settings.rabbitmq_url)
app = FastStream(broker)


class PaymentCreatedMessage(BaseModel):
    payment_id: UUID
    event_type: str


@broker.subscriber(settings.payments_queue)
async def handle_payment_created(message: PaymentCreatedMessage) -> None:
    if message.event_type != "payment.created":
        logger.warning("Unsupported payment event type: %s", message.event_type)
        return

    async with async_session_factory() as session:
        webhook_service = WebhookService(
            timeout_seconds=settings.webhook_timeout_seconds,
            retry_attempts=settings.webhook_retry_attempts,
            retry_base_delay_seconds=settings.webhook_retry_base_delay_seconds,
        )
        processor = PaymentProcessor(session, webhook_service)
        await processor.process_payment(message.payment_id)
