import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.broker.publisher import RabbitPublisher
from app.repositories.outbox_repository import OutboxRepository

logger = logging.getLogger(__name__)


MAX_ERROR_LENGTH = 2000


class OutboxService:
    def __init__(
        self,
        session: AsyncSession,
        publisher: RabbitPublisher,
        max_attempts: int,
    ) -> None:
        self._session = session
        self._publisher = publisher
        self._max_attempts = max_attempts
        self._repository = OutboxRepository(session)

    async def publish_pending(self, limit: int) -> int:
        events = await self._repository.get_pending(limit)
        published_count = 0

        for event in events:
            try:
                await self._publisher.publish_payment_event(event.payload)
            except Exception as error:
                logger.exception("Failed to publish outbox event %s", event.id)
                try:
                    error_message = str(error)[:MAX_ERROR_LENGTH]
                    await self._repository.increment_attempts(event, error_message)
                    if event.attempts >= self._max_attempts:
                        await self._repository.mark_failed(event, error_message)
                    await self._session.commit()
                except Exception:
                    await self._session.rollback()
                    logger.exception("Failed to update outbox event %s after publish error", event.id)
                continue

            try:
                await self._repository.mark_published(event)
                await self._session.commit()
                published_count += 1
            except Exception:
                await self._session.rollback()
                logger.exception("Failed to mark outbox event %s as published", event.id)

        return published_count
