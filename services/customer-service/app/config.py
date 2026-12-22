from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration du microservice Customer Service."""

    service_name: str = "customer-service"
    database_url: str = "sqlite:///./customer_dev.db"
    jwt_secret_key: str = "dev-only-secret-key-change-before-production-min-32-chars"
    jwt_algorithm: str = "HS256"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    log_level: str = "INFO"

    dapr_http_port: int = 3500
    dapr_pubsub_name: str = "pubsub"
    sales_service_app_id: str = "sales-service"
    dapr_timeout_seconds: float = 3.0

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def dapr_base_url(self) -> str:
        return f"http://localhost:{self.dapr_http_port}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
