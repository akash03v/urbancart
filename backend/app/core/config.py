from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Load configuration from environment variables and backend/.env."""

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    database_url: str
    test_database_url: str | None = None
    cors_origins: str = "http://localhost:3000"
    jwt_secret_key: str = Field(min_length=32)
    jwt_access_token_minutes: int = 15
    jwt_refresh_token_days: int = 7
    cookie_secure: bool = False
    cookie_samesite: str = "lax"
    auth_rate_limit_attempts: int = 5
    auth_rate_limit_window_seconds: int = 60
    frontend_url: str = "http://localhost:3000"
    public_api_base_url: str = "http://localhost:8000/api/v1"
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/api/v1/auth/google/callback"
    brevo_api_key: str = ""
    brevo_sender_email: str = ""
    brevo_sender_name: str = "UrbanCart"
    email_otp_minutes: int = 5
    email_otp_max_attempts: int = 5
    email_otp_resend_cooldown_seconds: int = 60
    password_reset_minutes: int = 30
    media_backend: str = "local"
    media_root: str = ""
    media_max_bytes: int = 5 * 1024 * 1024
    low_stock_threshold: int = 5
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""
    razorpay_mode: str = "test"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def google_oauth_configured(self) -> bool:
        return bool(self.google_client_id.strip() and self.google_client_secret.strip() and self.google_redirect_uri.strip())

    @property
    def email_delivery_configured(self) -> bool:
        return bool(self.brevo_api_key.strip() and self.brevo_sender_email.strip())

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"

    @property
    def razorpay_api_configured(self) -> bool:
        return bool(self.razorpay_key_id.strip() and self.razorpay_key_secret.strip())

    @property
    def razorpay_webhook_configured(self) -> bool:
        return bool(self.razorpay_webhook_secret.strip())

    @property
    def razorpay_live_keys(self) -> bool:
        return self.razorpay_key_id.strip().startswith("rzp_live_") and bool(self.razorpay_key_secret.strip())

    @property
    def razorpay_is_test_mode(self) -> bool:
        return self.razorpay_mode.strip().lower() != "live"

    @property
    def razorpay_payments_ready(self) -> bool:
        mode = self.razorpay_mode.strip().lower()
        key_id = self.razorpay_key_id.strip()
        if mode == "live":
            return self.razorpay_live_keys
        if mode != "test":
            return False
        if key_id.startswith("rzp_live_"):
            return False
        return self.razorpay_api_configured

    @property
    def cookie_secure_flag(self) -> bool:
        return True if self.is_production else self.cookie_secure

    @property
    def cookie_samesite_value(self) -> str:
        value = self.cookie_samesite.strip().lower() or "lax"
        if value not in {"lax", "strict", "none"}:
            return "lax"
        return value

    @property
    def sqlalchemy_database_url(self) -> str:
        url = self.database_url.strip()
        if not self.is_production or "sslmode=" in url:
            return url
        separator = "&" if "?" in url else "?"
        return f"{url}{separator}sslmode=require"

    @property
    def docs_enabled(self) -> bool:
        return not self.is_production

    @property
    def resolved_media_root(self) -> Path:
        if self.media_root.strip():
            return Path(self.media_root).expanduser().resolve()
        return (BACKEND_DIR / "var" / "media").resolve()


PLACEHOLDER_SECRETS = {
    "",
    "CHANGE_ME",
    "CHANGE_ME_TO_A_LONG_RANDOM_SECRET",
}


def production_configuration_errors(settings: Settings) -> list[str]:
    """Return production misconfiguration messages. Empty when not in production."""
    if not settings.is_production:
        return []

    errors: list[str] = []
    jwt_secret = settings.jwt_secret_key.strip()
    if jwt_secret in PLACEHOLDER_SECRETS or "CHANGE_ME" in jwt_secret or len(jwt_secret) < 32:
        errors.append("JWT_SECRET_KEY must be a unique value of at least 32 characters.")
    if not settings.database_url.strip().startswith("postgresql"):
        errors.append("DATABASE_URL must be a PostgreSQL URL.")
    if "sslmode=require" not in settings.sqlalchemy_database_url and "sslmode=verify-full" not in settings.sqlalchemy_database_url:
        errors.append("DATABASE_URL must use TLS with sslmode=require for Neon.")
    if any(token in settings.cors_origins for token in ("localhost", "127.0.0.1")):
        errors.append("CORS_ORIGINS must be the public HTTPS frontend origin.")
    if not settings.frontend_url.startswith("https://"):
        errors.append("FRONTEND_URL must be a public HTTPS URL.")
    if not settings.public_api_base_url.startswith("https://"):
        errors.append("PUBLIC_API_BASE_URL must be a public HTTPS URL.")
    if not settings.google_redirect_uri.startswith("https://"):
        errors.append("GOOGLE_REDIRECT_URI must be the public HTTPS callback URL.")
    if settings.cookie_samesite_value != "none":
        errors.append("COOKIE_SAMESITE must be none when the frontend and API use separate Railway hosts.")
    if settings.razorpay_mode.strip().lower() != "test":
        errors.append("RAZORPAY_MODE must remain test until live payments are approved.")
    if settings.razorpay_key_id.strip().startswith("rzp_live_"):
        errors.append("Live Razorpay keys are not allowed while Test Mode is required.")
    if not settings.razorpay_api_configured:
        errors.append("RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET must be Test Mode credentials.")
    if not settings.razorpay_webhook_configured:
        errors.append("RAZORPAY_WEBHOOK_SECRET must be set before public deployment.")
    if not settings.google_oauth_configured:
        errors.append("GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET must be set.")
    if not settings.email_delivery_configured:
        errors.append("BREVO_API_KEY and BREVO_SENDER_EMAIL must be set.")
    if settings.media_backend.strip().lower() != "local":
        errors.append("MEDIA_BACKEND currently supports local volume storage only.")
    return errors


@lru_cache
def get_settings() -> Settings:
    return Settings()
