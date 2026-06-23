import asyncio
import logging

from app.broker.publisher import RabbitPublisher
from app.config import get_settings
from app.core.logging import configure_logging
from app.db.session import async_session_factory
from app.services.outbox_service import OutboxService

logger = logging.getLogger(__name__)


async def run_outbox_publisher() -> None:
    configure_logging()
    settings = get_settings()
    publisher = RabbitPublisher(settings.rabbitmq_url, settings.payments_queue)

    await publisher.connect()
    try:
        while True:
            try:
                async with async_session_factory() as session:
                    service = OutboxService(
                        session=session,
                        publisher=publisher,
                        max_attempts=settings.outbox_max_attempts,
                    )
                    published_count = await service.publish_pending(settings.outbox_batch_size)

                if published_count > 0:
                    logger.info("Published %s outbox events", published_count)
            except Exception:
                logger.exception("Outbox publisher batch failed")

            await asyncio.sleep(settings.outbox_poll_interval_seconds)
    finally:
        await publisher.close()


if __name__ == "__main__":
    asyncio.run(run_outbox_publisher())
