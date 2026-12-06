from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./dev.db"
    secret_key: str = "dev-only-change-me"
    frontend_origin: str = "http://localhost:3000"
    access_token_minutes: int = 60 * 24
    admin_emails: str = ""  # comma-separated; only these users may edit the startup DB
    max_upload_bytes: int = 2 * 1024 * 1024

    llm_provider: str = "ollama"  # ollama | groq | none
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"
    ollama_num_ctx: int = 2048
    llm_temperature: float = 0.4
    llm_timeout_seconds: int = 120
    groq_api_key: str = ""
    groq_model: str = ""

    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_app_password: str = ""
    outbox_dir: str = "outbox"  # test emails are written here when SMTP is not configured

    # Matching weights (must sum to 1.0). Override via env: WEIGHT_SKILLS=0.4 ...
    weight_skills: float = 0.35
    weight_industry: float = 0.25
    weight_experience: float = 0.20
    weight_location: float = 0.10
    weight_goals: float = 0.10


@lru_cache
def get_settings() -> Settings:
    return Settings()
