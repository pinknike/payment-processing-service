from functools import cached_property, lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "payment-processing-service"
    app_env: str = "local"
    api_key: str = "local-api-key"

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "payments"
    postgres_user: str = "payments"
    postgres_password: str = "payments"

    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"
    payments_queue: str = "payments.new"
    outbox_batch_size: int = 50
    outbox_poll_interval_seconds: float = 2.0
    outbox_max_attempts: int = 3
    webhook_timeout_seconds: float = 5.0
    webhook_retry_attempts: int = 3
    webhook_retry_base_delay_seconds: float = 0.5

    @cached_property
    def database_url(self) -> str:
        return (
            "postgresql+asyncpg://"
            f"{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
