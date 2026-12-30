from app.core.config import Settings, production_configuration_errors


def _production_settings(**overrides: object) -> Settings:
    values = {
        "app_env": "production",
        "database_url": "postgresql+psycopg://urbancart_app:secret@db.example/urbancart?sslmode=require",
        "cors_origins": "https://urbancart-web.example",
        "jwt_secret_key": "production-jwt-secret-key-with-sufficient-length",
        "cookie_samesite": "none",
        "frontend_url": "https://urbancart-web.example",
        "public_api_base_url": "https://urbancart-api.example/api/v1",
        "google_client_id": "google-client-id",
        "google_client_secret": "google-client-secret",
        "google_redirect_uri": "https://urbancart-api.example/api/v1/auth/google/callback",
        "brevo_api_key": "brevo-test-key",
        "brevo_sender_email": "noreply@example.com",
        "razorpay_key_id": "rzp_test_urbancart",
        "razorpay_key_secret": "razorpay-test-secret",
        "razorpay_webhook_secret": "razorpay-webhook-secret",
        "razorpay_mode": "test",
        "media_backend": "local",
    }
    values.update(overrides)
    return Settings(**values)


def test_development_settings_skip_production_validation() -> None:
    settings = Settings(
        app_env="development",
        database_url="postgresql+psycopg://urbancart_app:secret@127.0.0.1:5432/urbancart",
        jwt_secret_key="development-jwt-secret-key-with-sufficient-length",
    )
    assert production_configuration_errors(settings) == []
    assert settings.docs_enabled is True
    assert settings.sqlalchemy_database_url == settings.database_url


def test_production_settings_require_tls_https_and_test_payments() -> None:
    settings = _production_settings()
    assert production_configuration_errors(settings) == []
    assert settings.docs_enabled is False
    assert settings.cookie_secure_flag is True
    assert settings.cookie_samesite_value == "none"


def test_production_database_url_adds_sslmode_when_missing() -> None:
    settings = _production_settings(database_url="postgresql+psycopg://urbancart_app:secret@db.example/urbancart")
    assert settings.sqlalchemy_database_url.endswith("?sslmode=require")
    assert production_configuration_errors(settings) == []


def test_production_rejects_localhost_live_keys_and_placeholder_jwt() -> None:
    settings = _production_settings(
        jwt_secret_key="CHANGE_ME_TO_A_LONG_RANDOM_SECRET_VALUE",
        cors_origins="http://localhost:3000",
        frontend_url="http://localhost:3000",
        cookie_samesite="lax",
        razorpay_mode="live",
        razorpay_key_id="rzp_live_should_not_run",
        razorpay_webhook_secret="",
    )
    errors = production_configuration_errors(settings)
    assert any("JWT_SECRET_KEY" in item for item in errors)
    assert any("CORS_ORIGINS" in item for item in errors)
    assert any("FRONTEND_URL" in item for item in errors)
    assert any("COOKIE_SAMESITE" in item for item in errors)
    assert any("RAZORPAY_MODE" in item for item in errors)
    assert any("Live Razorpay keys" in item for item in errors)
    assert any("RAZORPAY_WEBHOOK_SECRET" in item for item in errors)
