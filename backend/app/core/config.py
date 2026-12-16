from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Settings from environment variables, falling back to the project's .env file."""

    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "assistant"
    postgres_password: SecretStr = SecretStr("assistant")
    postgres_db: str = "business_assistant"

    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = "gemini-3.5-flash-lite"
    # Keeps the app under the per-minute limit. Your limits: https://aistudio.google.com/rate-limit
    gemini_requests_per_minute: int = Field(default=10, gt=0)

    # The password for the address on the Email page. Most providers need an app password.
    mailbox_password: SecretStr = SecretStr("")

    @property
    def database_url(self) -> URL:
        return self.database_url_for(self.postgres_db)

    def database_url_for(self, database: str) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=database,
        )

    @property
    def gemini_configured(self) -> bool:
        return bool(self.gemini_api_key.get_secret_value().strip())

    @property
    def mailbox_configured(self) -> bool:
        return bool(self.mailbox_password.get_secret_value())


@lru_cache
def get_settings() -> Settings:
    return Settings()
