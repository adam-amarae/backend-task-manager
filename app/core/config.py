from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "TaskForge API"
    app_env: str = "development"

    database_url: str = (
        "postgresql+psycopg://taskforge:taskforge"
        "@localhost:5432/taskforge"
    )

    jwt_secret_key: str = "development-only-secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf_8",
        extra="ignore",
    )

@lru_cache
def get_settings() -> Settings:
    return Settings()