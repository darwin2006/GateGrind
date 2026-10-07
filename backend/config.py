import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).parent.parent


class Settings(BaseSettings):
    # Supabase PostgreSQL or test database URL
    # Example: postgresql://postgres:YOUR_PASSWORD@YOUR_SUPABASE_HOST:5432/postgres
    database_url: str = "sqlite:///./vlsi_dev.db"
    max_submission_size_bytes: int = 100 * 1024  # 100 KB limit
    problems_dir: str = str(BASE_DIR / "problems")

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
