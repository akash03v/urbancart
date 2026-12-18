import re
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.cookies import ACCESS_COOKIE, CSRF_COOKIE, REFRESH_COOKIE
from app.core.database import SessionLocal
from app.core.email import MemoryEmailSender
from app.core.security import JWT_ALGORITHM, hash_password
from app.modules.users.models import User

REGISTER_PAYLOAD = {
    "email": "asha@example.com",
    "password": "correcthorse",
    "full_name": "Asha Mehta",
}


def _register(client: TestClient, csrf_headers: dict[str, str], payload: dict | None = None):
    return client.post("/api/v1/auth/register", json=payload or REGISTER_PAYLOAD, headers=csrf_headers)


def _latest_otp(mailbox: MemoryEmailSender) -> str:
    assert mailbox.last_message is not None
    match = re.search(r"\b(\d{6})\b", mailbox.last_message.text)
    assert match is not None
    return match.group(1)


def _verify_registered_user(client: TestClient, mailbox: MemoryEmailSender) -> None:
    csrf_headers = {"X-CSRF-Token": client.cookies.get(CSRF_COOKIE)}
    response = client.post(
        "/api/v1/auth/email/verify",
        json={"code": _latest_otp(mailbox)},
        headers=csrf_headers,
    )
    assert response.status_code == 200
    assert response.json()["email_verified"] is True


def test_register_login_me_logout_flow(
    client: TestClient, csrf_headers: dict[str, str], mailbox: MemoryEmailSender
) -> None:
    register_response = _register(client, csrf_headers)
    assert register_response.status_code == 201
    body = register_response.json()
    assert body["user"]["email"] == "asha@example.com"
    assert body["user"]["role"] == "customer"
    assert body["user"]["email_verified"] is False
    assert "password_hash" not in body["user"]
    assert "access_token" not in body
    assert ACCESS_COOKIE in register_response.cookies
    assert REFRESH_COOKIE in register_response.cookies
    _verify_registered_user(client, mailbox)

    me_response = client.get("/api/v1/auth/me")
    assert me_response.status_code == 200
    assert me_response.json()["full_name"] == "Asha Mehta"

    csrf_headers = {"X-CSRF-Token": client.cookies.get(CSRF_COOKIE)}
    logout_response = client.post("/api/v1/auth/logout", headers=csrf_headers)
    assert logout_response.status_code == 204

    me_after_logout = client.get("/api/v1/auth/me")
    assert me_after_logout.status_code == 401

    csrf_headers = {"X-CSRF-Token": client.get("/api/v1/auth/csrf").json()["csrf_token"]}
    refresh_after_logout = client.post("/api/v1/auth/refresh", headers=csrf_headers)
    assert refresh_after_logout.status_code == 401


def test_login_success(client: TestClient, csrf_headers: dict[str, str], mailbox: MemoryEmailSender) -> None:
    assert _register(client, csrf_headers).status_code == 201
    _verify_registered_user(client, mailbox)
    client.cookies.clear()

    csrf_headers = {"X-CSRF-Token": client.get("/api/v1/auth/csrf").json()["csrf_token"]}
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "asha@example.com", "password": "correcthorse"},
        headers=csrf_headers,
    )
    assert login_response.status_code == 200
    assert login_response.json()["user"]["email"] == "asha@example.com"


def test_invalid_credentials_are_generic(client: TestClient, csrf_headers: dict[str, str]) -> None:
    assert _register(client, csrf_headers).status_code == 201
    client.cookies.clear()
    csrf_headers = {"X-CSRF-Token": client.get("/api/v1/auth/csrf").json()["csrf_token"]}

    unknown_email = client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.com", "password": "correcthorse"},
        headers=csrf_headers,
    )
    wrong_password = client.post(
        "/api/v1/auth/login",
        json={"email": "asha@example.com", "password": "wrong-password"},
        headers=csrf_headers,
    )

    assert unknown_email.status_code == 401
    assert wrong_password.status_code == 401
    assert unknown_email.json()["error"]["code"] == "INVALID_CREDENTIALS"
    assert wrong_password.json()["error"]["message"] == unknown_email.json()["error"]["message"]


def test_duplicate_email_is_rejected(client: TestClient, csrf_headers: dict[str, str]) -> None:
    assert _register(client, csrf_headers).status_code == 201
    duplicate = _register(client, {"X-CSRF-Token": client.cookies.get(CSRF_COOKIE)})
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "EMAIL_ALREADY_REGISTERED"


def test_refresh_rotates_token(client: TestClient, csrf_headers: dict[str, str]) -> None:
    register_response = _register(client, csrf_headers)
    assert register_response.status_code == 201
    old_refresh = client.cookies.get(REFRESH_COOKIE)

    csrf_headers = {"X-CSRF-Token": client.cookies.get(CSRF_COOKIE)}
    refresh_response = client.post("/api/v1/auth/refresh", headers=csrf_headers)
    assert refresh_response.status_code == 200
    new_refresh = client.cookies.get(REFRESH_COOKIE)
    assert new_refresh
    assert new_refresh != old_refresh

    client.cookies.set(REFRESH_COOKIE, old_refresh, path="/api/v1/auth")
    reused = client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": client.cookies.get(CSRF_COOKIE)})
    assert reused.status_code == 401
    assert reused.json()["error"]["code"] == "INVALID_REFRESH_TOKEN"


def test_expired_access_token_is_rejected(client: TestClient, csrf_headers: dict[str, str]) -> None:
    register_response = _register(client, csrf_headers)
    user_id = register_response.json()["user"]["id"]
    settings = get_settings()
    expired = jwt.encode(
        {
            "sub": user_id,
            "role": "customer",
            "type": "access",
            "exp": int((datetime.now(UTC) - timedelta(minutes=1)).timestamp()),
        },
        settings.jwt_secret_key,
        algorithm=JWT_ALGORITHM,
    )
    client.cookies.set(ACCESS_COOKIE, expired)
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_csrf_is_required_for_login(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "asha@example.com", "password": "correcthorse"},
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "CSRF_FAILED"


def test_customer_cannot_access_admin_route(
    client: TestClient, csrf_headers: dict[str, str], mailbox: MemoryEmailSender
) -> None:
    assert _register(client, csrf_headers).status_code == 201
    _verify_registered_user(client, mailbox)
    response = client.get("/api/v1/admin/session")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_admin_can_access_admin_route(client: TestClient, csrf_headers: dict[str, str]) -> None:
    db: Session = SessionLocal()
    try:
        admin = User(
            id=uuid4(),
            email="admin@example.com",
            password_hash=hash_password("admin-password"),
            full_name="UrbanCart Admin",
            role="admin",
            is_active=True,
            email_verified=True,
        )
        db.add(admin)
        db.commit()
    finally:
        db.close()

    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "admin-password"},
        headers=csrf_headers,
    )
    assert login_response.status_code == 200
    response = client.get("/api/v1/admin/session")
    assert response.status_code == 200
    assert response.json()["role"] == "admin"


def test_public_registration_cannot_set_admin_role(client: TestClient, csrf_headers: dict[str, str]) -> None:
    payload = {**REGISTER_PAYLOAD, "role": "admin"}
    response = _register(client, csrf_headers, payload)
    assert response.status_code == 201
    assert response.json()["user"]["role"] == "customer"


def test_auth_rate_limit(client: TestClient, csrf_headers: dict[str, str]) -> None:
    last_status = None
    for _ in range(6):
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@example.com", "password": "correcthorse"},
            headers=csrf_headers,
        )
        last_status = response.status_code
    assert last_status == 429
    assert response.json()["error"]["code"] == "RATE_LIMITED"


def test_profile_update_and_password_change(
    client: TestClient, csrf_headers: dict[str, str], mailbox: MemoryEmailSender
) -> None:
    assert _register(client, csrf_headers).status_code == 201
    _verify_registered_user(client, mailbox)
    csrf_headers = {"X-CSRF-Token": client.cookies.get(CSRF_COOKIE)}

    profile = client.patch(
        "/api/v1/users/me",
        json={"full_name": "Asha M", "phone": "9876543210"},
        headers=csrf_headers,
    )
    assert profile.status_code == 200
    assert profile.json()["full_name"] == "Asha M"
    assert profile.json()["phone"] == "9876543210"

    password_change = client.post(
        "/api/v1/users/me/password",
        json={"current_password": "correcthorse", "new_password": "new-correcthorse"},
        headers=csrf_headers,
    )
    assert password_change.status_code == 204

    csrf_headers = {"X-CSRF-Token": client.get("/api/v1/auth/csrf").json()["csrf_token"]}
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "asha@example.com", "password": "new-correcthorse"},
        headers=csrf_headers,
    )
    assert login_response.status_code == 200
