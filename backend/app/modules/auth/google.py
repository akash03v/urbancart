from __future__ import annotations

import base64
import hashlib
import secrets
import ssl
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode

import certifi
import httpx
import jwt
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.errors import error_body
from app.core.config import get_settings
from app.core.security import generate_url_token, hash_token
from app.modules.auth.models import OAuthAccount, OAuthState, PendingGoogleLink
from app.modules.auth.service import get_user_by_email
from app.modules.auth.verification import issue_email_otp
from app.modules.users.models import User

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUERS = {"https://accounts.google.com", "accounts.google.com"}


def _error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail=error_body(code, message))


def require_google_oauth() -> None:
    if not get_settings().google_oauth_configured:
        raise _error(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "GOOGLE_OAUTH_NOT_CONFIGURED",
            "Google sign-in is not configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET.",
        )


def _pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("utf-8")).digest()).rstrip(b"=").decode("ascii")
    return verifier, challenge


def create_google_authorization_url(db: Session, *, purpose: str, user_id=None) -> str:
    require_google_oauth()
    settings = get_settings()
    state = generate_url_token()
    nonce = generate_url_token()
    verifier, challenge = _pkce_pair()

    db.add(
        OAuthState(
            state_hash=hash_token(state),
            nonce=nonce,
            code_verifier=verifier,
            purpose=purpose,
            user_id=user_id,
            expires_at=datetime.now(UTC) + timedelta(minutes=10),
        )
    )
    db.commit()

    query = urlencode(
        {
            "client_id": settings.google_client_id,
            "redirect_uri": settings.google_redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "nonce": nonce,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "prompt": "select_account",
        }
    )
    return f"{GOOGLE_AUTH_URL}?{query}"


def consume_oauth_state(db: Session, state: str) -> OAuthState:
    now = datetime.now(UTC)
    row = db.scalar(select(OAuthState).where(OAuthState.state_hash == hash_token(state)))
    if row is None or row.consumed_at is not None or row.expires_at <= now:
        raise _error(status.HTTP_400_BAD_REQUEST, "INVALID_OAUTH_STATE", "Google sign-in could not be verified.")
    row.consumed_at = now
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def exchange_google_code(code: str, code_verifier: str) -> dict:
    settings = get_settings()
    try:
        response = httpx.post(
            GOOGLE_TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri": settings.google_redirect_uri,
                "grant_type": "authorization_code",
                "code_verifier": code_verifier,
            },
            timeout=15.0,
        )
    except httpx.HTTPError as exc:
        raise _error(status.HTTP_502_BAD_GATEWAY, "GOOGLE_TOKEN_EXCHANGE_FAILED", "Unable to complete Google sign-in.") from exc

    if response.status_code >= 400:
        raise _error(status.HTTP_401_UNAUTHORIZED, "GOOGLE_TOKEN_EXCHANGE_FAILED", "Unable to complete Google sign-in.")
    return response.json()


def google_jwk_client() -> jwt.PyJWKClient:
    """Fetch Google signing keys with the certifi CA bundle.

    The framework Python build on this machine cannot verify public CAs through
    urllib's default SSL context, which made ID-token verification fail closed.
    """
    return jwt.PyJWKClient(
        GOOGLE_JWKS_URL,
        cache_keys=True,
        ssl_context=ssl.create_default_context(cafile=certifi.where()),
    )


def validate_google_id_token(id_token: str, *, nonce: str) -> dict:
    settings = get_settings()
    try:
        signing_key = google_jwk_client().get_signing_key_from_jwt(id_token)
        payload = jwt.decode(
            id_token,
            signing_key.key,
            algorithms=["RS256"],
            audience=settings.google_client_id,
        )
    except jwt.PyJWTError as exc:
        raise _error(status.HTTP_401_UNAUTHORIZED, "GOOGLE_TOKEN_INVALID", "Google sign-in could not be verified.") from exc

    if payload.get("iss") not in GOOGLE_ISSUERS:
        raise _error(status.HTTP_401_UNAUTHORIZED, "GOOGLE_TOKEN_INVALID", "Google sign-in could not be verified.")
    if payload.get("nonce") != nonce:
        raise _error(status.HTTP_401_UNAUTHORIZED, "GOOGLE_TOKEN_INVALID", "Google sign-in could not be verified.")
    if not payload.get("sub") or not payload.get("email"):
        raise _error(status.HTTP_401_UNAUTHORIZED, "GOOGLE_TOKEN_INVALID", "Google sign-in could not be verified.")
    return payload


def get_oauth_account(db: Session, provider_subject: str) -> OAuthAccount | None:
    return db.scalar(
        select(OAuthAccount).where(
            OAuthAccount.provider == "google",
            OAuthAccount.provider_subject == provider_subject,
        )
    )


def link_google_account(db: Session, user: User, *, subject: str, email: str) -> None:
    existing = get_oauth_account(db, subject)
    if existing and existing.user_id != user.id:
        raise _error(status.HTTP_409_CONFLICT, "GOOGLE_ACCOUNT_IN_USE", "This Google account is already linked to another user.")
    if existing:
        return

    db.add(
        OAuthAccount(
            user_id=user.id,
            provider="google",
            provider_subject=subject,
            email=email,
        )
    )
    db.commit()


def create_pending_google_link(db: Session, payload: dict) -> str:
    raw_token = generate_url_token()
    db.add(
        PendingGoogleLink(
            token_hash=hash_token(raw_token),
            provider_subject=payload["sub"],
            email=str(payload["email"]).strip().lower(),
            full_name=(payload.get("name") or payload["email"]).strip()[:120],
            google_email_verified=bool(payload.get("email_verified")),
            expires_at=datetime.now(UTC) + timedelta(minutes=10),
        )
    )
    db.commit()
    return raw_token


def consume_pending_google_link(db: Session, raw_token: str) -> PendingGoogleLink:
    now = datetime.now(UTC)
    row = db.scalar(select(PendingGoogleLink).where(PendingGoogleLink.token_hash == hash_token(raw_token)))
    if row is None or row.consumed_at is not None or row.expires_at <= now:
        raise _error(status.HTTP_400_BAD_REQUEST, "GOOGLE_LINK_EXPIRED", "Google account linking expired. Start again.")
    row.consumed_at = now
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def create_google_user(db: Session, payload: dict) -> User:
    email = str(payload["email"]).strip().lower()
    full_name = (payload.get("name") or email.split("@")[0]).strip()[:120]
    if len(full_name) < 2:
        full_name = "UrbanCart User"

    user = User(
        email=email,
        password_hash=None,
        full_name=full_name,
        role="customer",
        is_active=True,
        email_verified=bool(payload.get("email_verified")),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    link_google_account(db, user, subject=payload["sub"], email=email)
    if not user.email_verified:
        issue_email_otp(db, user)
    return user


def find_existing_email_user(db: Session, email: str) -> User | None:
    return get_user_by_email(db, email.strip().lower())
