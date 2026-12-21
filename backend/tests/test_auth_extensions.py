import re
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.cookies import ACCESS_COOKIE, CSRF_COOKIE, GOOGLE_LINK_COOKIE
from app.core.database import SessionLocal
from app.core.email import MemoryEmailSender, set_email_sender
from app.modules.auth.models import EmailOtp, PasswordResetToken
from app.modules.users.models import User

REGISTER_PAYLOAD = {
    "email": "asha@example.com",
    "password": "correcthorse",
    "full_name": "Asha Mehta",
}


def _csrf(client: TestClient) -> dict[str, str]:
    token = client.cookies.get(CSRF_COOKIE) or client.get("/api/v1/auth/csrf").json()["csrf_token"]
    return {"X-CSRF-Token": token}


def _register(client: TestClient, csrf_headers: dict[str, str], payload: dict | None = None):
    return client.post("/api/v1/auth/register", json=payload or REGISTER_PAYLOAD, headers=csrf_headers)


def _otp_from_mailbox(mailbox: MemoryEmailSender) -> str:
    assert mailbox.last_message is not None
    match = re.search(r"\b(\d{6})\b", mailbox.last_message.text)
    assert match is not None
    return match.group(1)


def test_unverified_user_cannot_update_profile(
    client: TestClient, csrf_headers: dict[str, str], mailbox: MemoryEmailSender
) -> None:
    assert _register(client, csrf_headers).status_code == 201
    assert mailbox.last_message is not None
    response = client.patch(
        "/api/v1/users/me",
        json={"full_name": "Asha M"},
        headers=_csrf(client),
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "EMAIL_NOT_VERIFIED"


def test_email_otp_verification_and_reuse(
    client: TestClient, csrf_headers: dict[str, str], mailbox: MemoryEmailSender
) -> None:
    assert _register(client, csrf_headers).status_code == 201
    code = _otp_from_mailbox(mailbox)

    wrong = client.post("/api/v1/auth/email/verify", json={"code": "000000"}, headers=_csrf(client))
    assert wrong.status_code == 400
    assert wrong.json()["error"]["code"] == "OTP_INVALID"

    verified = client.post("/api/v1/auth/email/verify", json={"code": code}, headers=_csrf(client))
    assert verified.status_code == 200
    assert verified.json()["email_verified"] is True

    reused = client.post("/api/v1/auth/email/verify", json={"code": code}, headers=_csrf(client))
    assert reused.status_code == 400


def test_email_otp_expiry(client: TestClient, csrf_headers: dict[str, str], mailbox: MemoryEmailSender) -> None:
    assert _register(client, csrf_headers).status_code == 201
    code = _otp_from_mailbox(mailbox)

    db: Session = SessionLocal()
    try:
        otp_row = db.query(EmailOtp).one()
        otp_row.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        db.add(otp_row)
        db.commit()
    finally:
        db.close()

    response = client.post("/api/v1/auth/email/verify", json={"code": code}, headers=_csrf(client))
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "OTP_EXPIRED"


def test_email_otp_attempt_limit(client: TestClient, csrf_headers: dict[str, str]) -> None:
    assert _register(client, csrf_headers).status_code == 201
    last = None
    for _ in range(5):
        last = client.post("/api/v1/auth/email/verify", json={"code": "000000"}, headers=_csrf(client))
    assert last is not None
    assert last.status_code == 400
    blocked = client.post("/api/v1/auth/email/verify", json={"code": "000000"}, headers=_csrf(client))
    assert blocked.status_code in {400, 429}


def test_otp_resend_cooldown(client: TestClient, csrf_headers: dict[str, str]) -> None:
    assert _register(client, csrf_headers).status_code == 201
    response = client.post("/api/v1/auth/email/resend", headers=_csrf(client))
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "OTP_RESEND_COOLDOWN"


def test_register_fails_when_email_delivery_is_not_configured(
    client: TestClient, csrf_headers: dict[str, str]
) -> None:
    set_email_sender(None)
    response = _register(client, csrf_headers)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "EMAIL_DELIVERY_NOT_CONFIGURED"


def test_forgot_password_does_not_enumerate_accounts(
    client: TestClient, csrf_headers: dict[str, str], mailbox: MemoryEmailSender
) -> None:
    assert _register(client, csrf_headers).status_code == 201
    mailbox.messages.clear()

    known = client.post(
        "/api/v1/auth/password/forgot",
        json={"email": "asha@example.com"},
        headers=_csrf(client),
    )
    unknown = client.post(
        "/api/v1/auth/password/forgot",
        json={"email": "missing@example.com"},
        headers=_csrf(client),
    )
    assert known.status_code == 200
    assert unknown.status_code == 200
    assert known.json()["message"] == unknown.json()["message"]
    assert mailbox.last_message is not None
    assert "missing@example.com" not in mailbox.last_message.to


def test_password_reset_is_single_use_and_revokes_sessions(
    client: TestClient, csrf_headers: dict[str, str], mailbox: MemoryEmailSender
) -> None:
    assert _register(client, csrf_headers).status_code == 201
    client.post("/api/v1/auth/email/verify", json={"code": _otp_from_mailbox(mailbox)}, headers=_csrf(client))
    mailbox.messages.clear()

    forgot = client.post(
        "/api/v1/auth/password/forgot",
        json={"email": "asha@example.com"},
        headers=_csrf(client),
    )
    assert forgot.status_code == 200
    assert mailbox.last_message is not None
    match = re.search(r"token=([A-Za-z0-9_\-]+)", mailbox.last_message.text)
    assert match is not None
    token = match.group(1)

    reset = client.post(
        "/api/v1/auth/password/reset",
        json={"token": token, "new_password": "new-correcthorse"},
        headers=_csrf(client),
    )
    assert reset.status_code == 204

    me_after_reset = client.get("/api/v1/auth/me")
    assert me_after_reset.status_code == 401

    reused = client.post(
        "/api/v1/auth/password/reset",
        json={"token": token, "new_password": "another-password"},
        headers=_csrf(client),
    )
    assert reused.status_code == 400
    assert reused.json()["error"]["code"] == "INVALID_RESET_TOKEN"

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "asha@example.com", "password": "new-correcthorse"},
        headers=_csrf(client),
    )
    assert login.status_code == 200


def test_expired_password_reset_token_is_rejected(
    client: TestClient, csrf_headers: dict[str, str], mailbox: MemoryEmailSender
) -> None:
    assert _register(client, csrf_headers).status_code == 201
    mailbox.messages.clear()
    client.post("/api/v1/auth/password/forgot", json={"email": "asha@example.com"}, headers=_csrf(client))
    match = re.search(r"token=([A-Za-z0-9_\-]+)", mailbox.last_message.text if mailbox.last_message else "")
    assert match is not None

    db: Session = SessionLocal()
    try:
        token_row = db.query(PasswordResetToken).one()
        token_row.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        db.add(token_row)
        db.commit()
    finally:
        db.close()

    response = client.post(
        "/api/v1/auth/password/reset",
        json={"token": match.group(1), "new_password": "new-correcthorse"},
        headers=_csrf(client),
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_RESET_TOKEN"


def test_google_start_requires_configuration(client: TestClient) -> None:
    response = client.get("/api/v1/auth/google/start", follow_redirects=False)
    assert response.status_code == 302
    assert "google_not_configured" in response.headers["location"]


def test_google_callback_creates_user_from_subject(
    client: TestClient, monkeypatch
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "google_client_id", "test-google-client")
    monkeypatch.setattr(settings, "google_client_secret", "test-google-secret")

    start = client.get("/api/v1/auth/google/start", follow_redirects=False)
    assert start.status_code == 302
    query = parse_qs(urlparse(start.headers["location"]).query)
    state = query["state"][0]
    nonce = query["nonce"][0]

    monkeypatch.setattr(
        "app.modules.auth.router.exchange_google_code",
        lambda code, verifier: {"id_token": "fake-id-token"},
    )
    monkeypatch.setattr(
        "app.modules.auth.router.validate_google_id_token",
        lambda id_token, nonce: {
            "sub": "google-subject-1",
            "email": "google.user@example.com",
            "email_verified": True,
            "name": "Google User",
            "nonce": nonce,
        },
    )

    callback = client.get(
        f"/api/v1/auth/google/callback?code=test-code&state={state}",
        follow_redirects=False,
    )
    assert callback.status_code == 302
    assert callback.headers["location"].endswith("/")
    assert ACCESS_COOKIE in callback.cookies

    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "google.user@example.com"
    assert me.json()["has_password"] is False
    assert nonce


def test_google_does_not_silently_merge_existing_email(
    client: TestClient, csrf_headers: dict[str, str], mailbox: MemoryEmailSender, monkeypatch
) -> None:
    assert _register(client, csrf_headers).status_code == 201
    client.post("/api/v1/auth/email/verify", json={"code": _otp_from_mailbox(mailbox)}, headers=_csrf(client))
    client.cookies.clear()

    settings = get_settings()
    monkeypatch.setattr(settings, "google_client_id", "test-google-client")
    monkeypatch.setattr(settings, "google_client_secret", "test-google-secret")

    start = client.get("/api/v1/auth/google/start", follow_redirects=False)
    state = parse_qs(urlparse(start.headers["location"]).query)["state"][0]
    monkeypatch.setattr(
        "app.modules.auth.router.exchange_google_code",
        lambda code, verifier: {"id_token": "fake-id-token"},
    )
    monkeypatch.setattr(
        "app.modules.auth.router.validate_google_id_token",
        lambda id_token, nonce: {
            "sub": "google-subject-existing",
            "email": "asha@example.com",
            "email_verified": True,
            "name": "Asha Mehta",
        },
    )

    callback = client.get(
        f"/api/v1/auth/google/callback?code=test-code&state={state}",
        follow_redirects=False,
    )
    assert callback.status_code == 302
    assert callback.headers["location"].endswith("/link-account")
    assert GOOGLE_LINK_COOKIE in callback.cookies
    assert ACCESS_COOKIE not in callback.cookies

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "asha@example.com", "password": "correcthorse"},
        headers=_csrf(client),
    )
    assert login.status_code == 200
    linked = client.post("/api/v1/auth/google/link", headers=_csrf(client))
    assert linked.status_code == 200

    db: Session = SessionLocal()
    try:
        user = db.query(User).filter(User.email == "asha@example.com").one()
        assert len(user.oauth_accounts) == 1
    finally:
        db.close()


def test_google_jwks_client_uses_verified_ssl_context() -> None:
    import ssl

    from app.modules.auth.google import google_jwk_client

    client = google_jwk_client()
    assert client.ssl_context is not None
    assert client.ssl_context.verify_mode == ssl.CERT_REQUIRED
    assert client.ssl_context.check_hostname is True


def test_invalid_google_state_is_rejected(client: TestClient, monkeypatch) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "google_client_id", "test-google-client")
    monkeypatch.setattr(settings, "google_client_secret", "test-google-secret")
    response = client.get("/api/v1/auth/google/callback?code=abc&state=not-a-real-state", follow_redirects=False)
    assert response.status_code == 302
    assert "google_invalid" in response.headers["location"]


def test_safe_internal_path_rejects_open_redirects() -> None:
    from app.modules.auth.redirects import post_login_path, safe_internal_path

    assert safe_internal_path("/account") == "/account"
    assert safe_internal_path("/cart?coupon=WELCOME10") == "/cart?coupon=WELCOME10"
    assert safe_internal_path("https://evil.example") == "/"
    assert safe_internal_path("//evil.example") == "/"
    assert safe_internal_path("/\\evil.example") == "/"
    assert safe_internal_path("/login") == "/"

    customer = User(email="asha@example.com", full_name="Asha Mehta", role="customer", email_verified=True)
    admin = User(email="admin@example.com", full_name="Admin", role="admin", email_verified=True)
    unverified = User(email="new@example.com", full_name="New User", role="customer", email_verified=False)
    assert post_login_path(customer, "/account") == "/account"
    assert post_login_path(customer, "https://evil.example") == "/"
    assert post_login_path(customer, "/admin") == "/"
    assert post_login_path(admin, "/account") == "/admin"
    assert post_login_path(admin, "/admin/products") == "/admin/products"
    assert post_login_path(unverified, "/account") == "/verify-email?next=/account"


def test_google_login_honours_safe_return_path(client: TestClient, monkeypatch) -> None:
    from app.core.cookies import AUTH_NEXT_COOKIE

    settings = get_settings()
    monkeypatch.setattr(settings, "google_client_id", "test-google-client")
    monkeypatch.setattr(settings, "google_client_secret", "test-google-secret")

    start = client.get("/api/v1/auth/google/start?next=/account", follow_redirects=False)
    assert start.status_code == 302
    assert start.cookies.get(AUTH_NEXT_COOKIE) in {"/account", '"/account"', "%2Faccount"}
    state = parse_qs(urlparse(start.headers["location"]).query)["state"][0]

    monkeypatch.setattr(
        "app.modules.auth.router.exchange_google_code",
        lambda code, verifier: {"id_token": "fake-id-token"},
    )
    monkeypatch.setattr(
        "app.modules.auth.router.validate_google_id_token",
        lambda id_token, nonce: {
            "sub": "google-subject-next",
            "email": "google.next@example.com",
            "email_verified": True,
            "name": "Google Next",
        },
    )

    callback = client.get(
        f"/api/v1/auth/google/callback?code=test-code&state={state}",
        follow_redirects=False,
    )
    assert callback.status_code == 302
    assert callback.headers["location"].endswith("/account")


def test_google_login_rejects_open_return_path(client: TestClient, monkeypatch) -> None:
    from app.core.cookies import AUTH_NEXT_COOKIE

    settings = get_settings()
    monkeypatch.setattr(settings, "google_client_id", "test-google-client")
    monkeypatch.setattr(settings, "google_client_secret", "test-google-secret")

    start = client.get("/api/v1/auth/google/start?next=https://evil.example", follow_redirects=False)
    assert start.status_code == 302
    assert AUTH_NEXT_COOKIE not in start.cookies
    state = parse_qs(urlparse(start.headers["location"]).query)["state"][0]

    monkeypatch.setattr(
        "app.modules.auth.router.exchange_google_code",
        lambda code, verifier: {"id_token": "fake-id-token"},
    )
    monkeypatch.setattr(
        "app.modules.auth.router.validate_google_id_token",
        lambda id_token, nonce: {
            "sub": "google-subject-open",
            "email": "google.open@example.com",
            "email_verified": True,
            "name": "Google Open",
        },
    )

    callback = client.get(
        f"/api/v1/auth/google/callback?code=test-code&state={state}",
        follow_redirects=False,
    )
    assert callback.status_code == 302
    assert callback.headers["location"].endswith("/")
