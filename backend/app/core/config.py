from pathlib import Path

try:
    from pydantic_settings import BaseSettings, SettingsConfigDict
except ImportError:  # pragma: no cover - fallback for older environments
    from pydantic import BaseSettings
    SettingsConfigDict = None


ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite+aiosqlite:///./app.db"
    REDIS_URL: str = "redis://localhost:6379/0"
    SECRET_KEY: str = "change-me"
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    TESTING: bool = False
    DEFAULT_TEST_EMAIL: str = "admin@example.com"
    DEFAULT_TEST_PASSWORD: str = "testpass"

    # file upload defaults
    FILE_UPLOAD_MAX_SIZE_BYTES: int = 10485760  # 10 MB
    FILE_UPLOAD_ALLOWED_MIME: str = "application/pdf,image/png,image/jpeg,text/plain,text/csv,application/octet-stream,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,application/zip"

    # storage and S3 settings (optional)
    STORAGE_DRIVER: str = "local"  # 'local' or 's3'
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = ""
    S3_BUCKET_NAME: str = ""

    # SMTP settings
    SMTP_HOST: str = ""
    SMTP_PORT: int = 25
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = "noreply@example.com"
    SMTP_USE_TLS: bool = True
    TAX_RATE: float = 0.0

    if SettingsConfigDict is not None:
        model_config = SettingsConfigDict(env_file=str(ENV_FILE), env_file_encoding="utf-8", extra="ignore")
    else:  # pragma: no cover - legacy pydantic v1 fallback
        class Config:
            env_file = str(ENV_FILE)
            env_file_encoding = "utf-8"


settings = Settings()
