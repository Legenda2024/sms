from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "SMS Monitor"
    api_prefix: str = "/api"

    database_url: str = "postgresql://postgres:postgres@db:5432/sms_monitor"

    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    telegram_enable_forwarding: bool = False

    poller_interval_seconds: int = 20
    redact_sensitive_digits: bool = True


settings = Settings()
