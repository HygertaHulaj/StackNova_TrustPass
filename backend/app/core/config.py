"""Central configuration (12-factor; values come from environment / .env)."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    database_url: str = "postgresql+psycopg://trustpass:trustpass_dev_only@127.0.0.1:5432/trustpass"
    jwt_secret: str = Field(default="", repr=False)
    seed_demo_password: str = Field(default="", repr=False)
    session_cookie_name: str = "tp_session"
    session_ttl_minutes: int = 480
    login_max_failures: int = 5
    login_window_seconds: int = 300
    allowed_origins: str = "http://localhost:5173"  # comma-separated; checked on state-changing requests
    public_app_url: str = "http://localhost:5173"

    registry_url: str = "http://127.0.0.1:6060"
    registry_timeout_seconds: float = 120.0
    blockchain_rpc_url: str = "http://127.0.0.1:8545"
    blockchain_chain_id: int = 31337
    blockchain_timeout_seconds: float = 10.0
    # COOKIE_SECURE overrides the default (Secure outside development/test). Set false ONLY for a plain-HTTP
    # LAN demo (browsers drop Secure cookies on http:// except localhost); keep true behind HTTPS.
    cookie_secure_override: bool | None = Field(default=None, validation_alias="COOKIE_SECURE")

    @property
    def cookie_secure(self) -> bool:
        if self.cookie_secure_override is not None:
            return self.cookie_secure_override
        return self.app_env != "development" and self.app_env != "test"


@lru_cache
def get_settings() -> Settings:
    return Settings()
