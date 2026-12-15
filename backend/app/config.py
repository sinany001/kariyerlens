from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    # PostgreSQL in production (see docker-compose.yml); SQLite is a zero-setup fallback for local dev.
    database_url: str = f"sqlite:///{BACKEND_DIR / 'kariyerlens.db'}"
    jwt_secret: str = "change-me-in-production"
    jwt_expire_minutes: int = 60 * 24
    cors_origins: str = "http://localhost:5173"
    upload_max_mb: int = 5

    # Optional LLM recommendations through any chat-completions compatible API.
    # All three of base URL, key and model must be set; otherwise the rule-based engine is used.
    llm_base_url: str | None = None
    llm_api_key: str | None = None
    llm_model: str | None = None
    llm_enabled: bool = True

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_enabled and self.llm_base_url and self.llm_api_key and self.llm_model)


settings = Settings()
