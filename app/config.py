from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://user:pass@localhost:5432/aiapp"
    REDIS_URL: str = "rediss://localhost:6379/0"
    OPENAI_API_KEY: str = ""
    MASTER_ENCRYPTION_KEY: str = ""
    SENDGRID_API_KEY: str = ""
    FEATURE_PDF_ENABLED: bool = False
    RATE_LIMIT_STORAGE_URI: str = "memory://"
    LOG_LEVEL: str = "INFO"
    ENV: str = "development"
    
    DEFAULT_MODEL: str = "gpt-4o-mini"
    DEFAULT_TEMPERATURE: float = 0.7
    DEFAULT_MAX_TOKENS: int = 500
    DEFAULT_RATE_LIMIT: int = 60  # requests per minute

    class Config:
        env_file = ".env"
        extra = "allow"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()