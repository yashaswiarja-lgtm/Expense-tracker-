from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Smart Expense Tracker"
    environment: str = "dev"

    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/expense_tracker"

    # If true, create tables at startup (dev convenience). Prefer Alembic in prod.
    db_auto_create: bool = True

    # If true, enable transformer-based NLP (heavier). Otherwise uses fast rules.
    nlp_use_transformer: bool = False


settings = Settings()

