# Payment Processing Service

Асинхронный сервис процессинга платежей.

## Что реализовано

- FastAPI API
- PostgreSQL
- async SQLAlchemy 2.0
- Alembic
- RabbitMQ/FastStream
- Outbox Pattern
- идемпотентность через Idempotency-Key
- обработка платежей через consumer
- webhook с retry
- Docker Compose
- Poetry

## Архитектура

```text
POST /payments
-> payments + outbox в одной транзакции
-> outbox-publisher публикует событие в payments.new
-> consumer читает событие
-> PaymentProcessor обрабатывает платеж
-> WebhookService отправляет результат
```

## Запуск

```bash
docker compose build
docker compose up -d postgres rabbitmq
docker compose run --rm api alembic upgrade head
docker compose up -d
```

RabbitMQ UI: http://localhost:15672

Логин/пароль: `guest` / `guest`

## Проверка API

Создание платежа:

```bash
http POST :8000/api/v1/payments \
  X-API-Key:local-api-key \
  Idempotency-Key:test-payment-1 \
  amount:=1000 \
  currency=RUB \
  description="test payment" \
  metadata:='{"order_id":"order-1"}' \
  webhook_url="https://example.com/webhook"
```

Проверка статуса:

```bash
http GET :8000/api/v1/payments/<payment_id> \
  X-API-Key:local-api-key
```

## Переменные окружения

- API_KEY
- POSTGRES_HOST
- POSTGRES_PORT
- POSTGRES_DB
- POSTGRES_USER
- POSTGRES_PASSWORD
- RABBITMQ_URL
- PAYMENTS_QUEUE
- OUTBOX_BATCH_SIZE
- OUTBOX_POLL_INTERVAL_SECONDS
- OUTBOX_MAX_ATTEMPTS
- WEBHOOK_TIMEOUT_SECONDS
- WEBHOOK_RETRY_ATTEMPTS
- WEBHOOK_RETRY_BASE_DELAY_SECONDS

## Идемпотентность

- Повторный `POST` с тем же `Idempotency-Key` не создает новый платеж.
- Consumer обновляет статус атомарно только если платеж еще находится в статусе `pending`.

## Outbox Pattern

- Payment и outbox event создаются в одной транзакции.
- Отдельный publisher доставляет события в RabbitMQ.
- Это защищает от потери событий при сбоях между записью платежа и публикацией события.
- Доставка работает по модели at-least-once delivery: событие может быть опубликовано повторно при падении после publish.
- Consumer защищен от повторной обработки атомарным обновлением payment только из статуса `pending`.

## Webhook

- После обработки платежа отправляется `POST` на `webhook_url`.
- Webhook retry не откатывает статус платежа.
- Если webhook недоступен, ошибка логируется.

## Полезные команды

```bash
docker compose ps
docker compose logs api
docker compose logs outbox-publisher
docker compose logs consumer
docker compose down
```
