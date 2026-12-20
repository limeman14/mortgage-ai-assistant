from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_ignore_empty=True,
        extra="ignore",
    )

    admin_database_url: str = "postgresql://mortgage_admin:mortgage_admin@localhost:5432/mortgage"
    database_url: str = "postgresql://mortgage_app:mortgage_app@localhost:5432/mortgage"

    db_pool_min_size: int = 1
    db_pool_max_size: int = 10
    log_level: str = "INFO"

    temporal_host: str = "localhost:7233"
    temporal_task_queue: str = "mortgage-queue"


@lru_cache
def get_settings() -> Settings:
    return Settings()
