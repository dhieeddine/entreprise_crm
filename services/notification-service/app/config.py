from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration du microservice Notification Service."""

    service_name: str = "notification-service"
    database_url: str = "sqlite:///./notification_dev.db"
    jwt_secret_key: str = "dev-only-secret-key-change-before-production-min-32-chars"
    jwt_algorithm: str = "HS256"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    log_level: str = "INFO"
    dapr_pubsub_name: str = "pubsub"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
