from typing import Any

from faststream.rabbit import RabbitBroker


class RabbitPublisher:
    def __init__(self, rabbitmq_url: str, payments_queue: str) -> None:
        self._broker = RabbitBroker(rabbitmq_url)
        self._payments_queue = payments_queue

    async def connect(self) -> None:
        await self._broker.connect()

    async def close(self) -> None:
        await self._broker.close()

    async def publish_payment_event(self, payload: dict[str, Any]) -> None:
        await self._broker.publish(payload, queue=self._payments_queue)
