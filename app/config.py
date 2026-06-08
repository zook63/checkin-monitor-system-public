from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration for the parent-monitoring video service."""

    secret_key: str = "dev-video-secret-change-me-to-a-long-random-string-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # Short-lived, signed access for video so streams/recordings are never public.
    stream_token_expire_minutes: int = 5
    recording_url_expire_minutes: int = 5
    url_signing_secret: str = "dev-url-signing-secret-change-me-to-a-long-random-string"
    recording_base_url: str = "https://recordings.video.example/clips"

    database_url: str = "sqlite:///./video.db"
    seed_on_startup: bool = True

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
