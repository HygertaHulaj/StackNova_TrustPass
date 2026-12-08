"""Central configuration (12-factor; values come from environment / .env)."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    database_url: str = "postgresql+psycopg://trustpass:trustpass@localhost:5432/trustpass"
    jwt_secret: str = Field(default="", repr=False)
    public_app_url: str = "http://localhost:5173"

    registry_url: str = "http://localhost:6060"
    registry_timeout_seconds: float = 120.0
    blockchain_rpc_url: str = "http://localhost:8545"
    blockchain_chain_id: int = 31337
    blockchain_timeout_seconds: float = 10.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
