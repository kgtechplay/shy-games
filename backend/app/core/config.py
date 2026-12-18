from __future__ import annotations

from functools import lru_cache
from typing import Annotated, Literal
from urllib.parse import quote_plus

from pydantic import Field
from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

StorageBackend = Literal["local", "supabase", "auto"]


class Settings(BaseSettings):
    app_name: str = Field(default="Shy Games API", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    debug: bool = Field(default=True, alias="DEBUG")
    api_host: str = Field(default="127.0.0.1", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "https://localhost",
            "capacitor://localhost",
        ],
        alias="CORS_ORIGINS",
    )

    # local = in-memory stores for local testing
    # supabase = Postgres on Supabase for deployed servers
    # auto = local when APP_ENV is development/test, otherwise supabase
    storage_backend: StorageBackend = Field(default="auto", alias="STORAGE_BACKEND")
    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/shy_games",
        alias="DATABASE_URL",
    )

    supabase_url: str = Field(default="", alias="SUPABASE_URL")
    supabase_db_host: str = Field(default="", alias="SUPABASE_DB_HOST")
    supabase_db_port: int = Field(default=6543, alias="SUPABASE_DB_PORT")
    supabase_db_name: str = Field(default="postgres", alias="SUPABASE_DB_NAME")
    supabase_db_user: str = Field(default="", alias="SUPABASE_DB_USER")
    supabase_db_password: str = Field(default="", alias="SUPABASE_DB_PASSWORD")
    supabase_db_session_port: int = Field(default=5432, alias="SUPABASE_DB_SESSION_PORT")

    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-6-luna", alias="OPENAI_MODEL")
    # Used only for reasoning models such as gpt-6-luna. medium is the quality default.
    openai_reasoning_effort: str = Field(default="medium", alias="OPENAI_REASONING_EFFORT")
    llm_timeout_seconds: int = Field(default=90, alias="LLM_TIMEOUT_SECONDS")

    enable_email_features: bool = Field(default=False, alias="ENABLE_EMAIL_FEATURES")
    gmail_sender_email: str = Field(default="", alias="GMAIL_SENDER_EMAIL")
    gmail_app_password: str = Field(default="", alias="GMAIL_APP_PASSWORD")
    gmail_smtp_host: str = Field(default="smtp.gmail.com", alias="GMAIL_SMTP_HOST")
    gmail_smtp_port: int = Field(default=587, alias="GMAIL_SMTP_PORT")
    email_from_name: str = Field(default="Shy Games", alias="EMAIL_FROM_NAME")

    # Public URL of the frontend. Used for sign-in links inside account emails.
    frontend_base_url: str = Field(default="http://localhost:5173", alias="FRONTEND_BASE_URL")

    # Local-only bootstrap accounts (STORAGE_BACKEND=local). Keep these distinct from hosted IDs.
    local_admin_username: str = Field(default="localadmin", alias="LOCAL_ADMIN_USERNAME")
    local_admin_password: str = Field(default="local-admin-123", alias="LOCAL_ADMIN_PASSWORD")
    local_admin_display_name: str = Field(default="Local Admin", alias="LOCAL_ADMIN_DISPLAY_NAME")
    local_player_1_login: str = Field(default="local01", alias="LOCAL_PLAYER_1_LOGIN")
    local_player_1_password: str = Field(default="local-play-123", alias="LOCAL_PLAYER_1_PASSWORD")
    local_player_1_name: str = Field(default="Local Shyla", alias="LOCAL_PLAYER_1_NAME")
    local_player_2_login: str = Field(default="local02", alias="LOCAL_PLAYER_2_LOGIN")
    local_player_2_password: str = Field(default="local-story-123", alias="LOCAL_PLAYER_2_PASSWORD")
    local_player_2_name: str = Field(default="Local Nya", alias="LOCAL_PLAYER_2_NAME")

    # Hosted/Supabase-only bootstrap admin. Do not reuse local* login IDs here.
    admin_bootstrap_username: str = Field(default="admin", alias="ADMIN_BOOTSTRAP_USERNAME")
    admin_bootstrap_password: str = Field(default="change-me-now", alias="ADMIN_BOOTSTRAP_PASSWORD")
    admin_bootstrap_display_name: str = Field(default="Shy Admin", alias="ADMIN_BOOTSTRAP_DISPLAY_NAME")
    admin_response_email: str = Field(default="", alias="ADMIN_RESPONSE_EMAIL")
    # If true, also seed hosted demo players with HOSTED_PLAYER_* credentials.
    hosted_seed_demo_players: bool = Field(default=False, alias="HOSTED_SEED_DEMO_PLAYERS")
    hosted_player_1_login: str = Field(default="host01", alias="HOSTED_PLAYER_1_LOGIN")
    hosted_player_1_password: str = Field(default="host-play-123", alias="HOSTED_PLAYER_1_PASSWORD")
    hosted_player_1_name: str = Field(default="Hosted Shyla", alias="HOSTED_PLAYER_1_NAME")
    hosted_player_2_login: str = Field(default="host02", alias="HOSTED_PLAYER_2_LOGIN")
    hosted_player_2_password: str = Field(default="host-story-123", alias="HOSTED_PLAYER_2_PASSWORD")
    hosted_player_2_name: str = Field(default="Hosted Nya", alias="HOSTED_PLAYER_2_NAME")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                return value
            return [item.strip() for item in stripped.split(",") if item.strip()]
        return value

    @field_validator("storage_backend", mode="before")
    @classmethod
    def normalize_storage_backend(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower() or "auto"
        return value

    @property
    def resolved_storage_backend(self) -> Literal["local", "supabase"]:
        if self.storage_backend == "local":
            return "local"
        if self.storage_backend == "supabase":
            return "supabase"
        env = self.app_env.strip().lower()
        if env in {"development", "dev", "local", "test"}:
            return "local"
        return "supabase"

    @property
    def uses_supabase(self) -> bool:
        return self.resolved_storage_backend == "supabase"

    @property
    def uses_local_storage(self) -> bool:
        return self.resolved_storage_backend == "local"

    def build_supabase_database_url(self, *, session_mode: bool = False) -> str:
        if not (
            self.supabase_db_host.strip()
            and self.supabase_db_user.strip()
            and self.supabase_db_password.strip()
        ):
            raise ValueError(
                "Supabase database settings are incomplete. "
                "Set SUPABASE_DB_HOST, SUPABASE_DB_USER, and SUPABASE_DB_PASSWORD."
            )

        port = self.supabase_db_session_port if session_mode else self.supabase_db_port
        password = quote_plus(self.supabase_db_password.strip())
        user = quote_plus(self.supabase_db_user.strip())
        host = self.supabase_db_host.strip()
        db_name = self.supabase_db_name.strip() or "postgres"
        return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{db_name}"

    @property
    def effective_database_url(self) -> str:
        if self.uses_supabase:
            return self.build_supabase_database_url(session_mode=False)
        return self.database_url

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
