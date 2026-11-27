from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI-Powered System Monitoring"
    environment: str = "development"
    database_url: str = "sqlite:///./monitor.db"
    redis_url: str = "redis://localhost:6379/0"
    redis_cache_ttl: int = 30
    collection_interval_seconds: float = 2.0
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    llm_provider: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_base_url: str = ""
    llm_timeout_seconds: float = 30.0

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
