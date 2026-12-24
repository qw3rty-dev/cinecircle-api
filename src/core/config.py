from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    TMDB_ACCESS_TOKEN: SecretStr
    DATABASE_URL: str
    TEST_DATABASE_URL: str | None = None
    REDIS_URL: str
    SECRET_KEY: SecretStr
    ALGORITHM: str
    BREVO_API_KEY: SecretStr
    FROM_EMAIL: str
    BREVO_URL: str = "https://api.brevo.com/v3/smtp/email"
    GROQ_API_KEY: SecretStr
    RATE_LIMITING_STATUS: bool
    CORS_ORIGINS: list[str]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
