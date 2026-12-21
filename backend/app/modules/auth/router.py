import logging

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.common.rate_limit import enforce_auth_rate_limit
from app.core.config import get_settings
from app.core.cookies import (
    AUTH_NEXT_COOKIE,
    GOOGLE_LINK_COOKIE,
    GUEST_COOKIE,
    REFRESH_COOKIE,
    clear_auth_cookies,
    clear_auth_next_cookie,
    clear_google_link_cookie,
    clear_guest_cookie,
    set_auth_cookies,
    set_auth_next_cookie,
    set_csrf_cookie,
    set_google_link_cookie,
)
from app.core.database import get_db
from app.core.security import generate_csrf_token
from app.modules.auth.dependencies import get_current_user, get_optional_user
from app.modules.auth.google import (
    consume_oauth_state,
    consume_pending_google_link,
    create_google_authorization_url,
    create_google_user,
    create_pending_google_link,
    exchange_google_code,
    find_existing_email_user,
    get_oauth_account,
    link_google_account,
    require_google_oauth,
    validate_google_id_token,
)
from app.modules.auth.password_reset import request_password_reset, reset_password
from app.modules.auth.redirects import post_login_path, safe_internal_path
from app.modules.auth.schemas import (
    AuthProvidersResponse,
    AuthResponse,
    CsrfResponse,
    EmailVerifyRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    ResetPasswordRequest,
)
from app.modules.auth.service import (
    authenticate_user,
    issue_session,
    register_customer,
    revoke_refresh_token,
    rotate_refresh_token,
)
from app.modules.auth.verification import issue_email_otp, verify_email_otp
from app.modules.cart.service import merge_guest_shop
from app.modules.users.models import User
from app.modules.users.schemas import UserPublic, serialize_user

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)


def _set_session_cookies(response: Response, access_token: str, refresh_token: str, csrf_token: str, expires_in: int) -> None:
    set_auth_cookies(
        response,
        access_token=access_token,
        refresh_token=refresh_token,
        csrf_token=csrf_token,
        access_max_age=expires_in,
    )


def _merge_guest_after_login(db: Session, request: Request, response: Response, user: User) -> None:
    raw_guest = request.cookies.get(GUEST_COOKIE)
    if not raw_guest:
        return
    merge_guest_shop(db, user, raw_guest)
    clear_guest_cookie(response)


def _frontend_redirect(path: str) -> RedirectResponse:
    settings = get_settings()
    return RedirectResponse(url=f"{settings.frontend_url.rstrip('/')}{path}", status_code=status.HTTP_302_FOUND)


@router.get("/csrf", response_model=CsrfResponse)
def get_csrf_token(response: Response) -> CsrfResponse:
    csrf_token = generate_csrf_token()
    set_csrf_cookie(response, csrf_token)
    return CsrfResponse(csrf_token=csrf_token)


@router.get("/providers", response_model=AuthProvidersResponse)
def auth_providers() -> AuthProvidersResponse:
    settings = get_settings()
    from app.core.email import MemoryEmailSender, get_email_sender

    email_ready = settings.email_delivery_configured or isinstance(get_email_sender(), MemoryEmailSender)
    return AuthProvidersResponse(google=settings.google_oauth_configured, email_delivery=email_ready)


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    enforce_auth_rate_limit(request)
    user = register_customer(db, payload)
    access_token, refresh_token, csrf_token, expires_in = issue_session(db, user)
    _set_session_cookies(response, access_token, refresh_token, csrf_token, expires_in)
    _merge_guest_after_login(db, request, response, user)
    return AuthResponse(user=serialize_user(user), expires_in=expires_in)


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    enforce_auth_rate_limit(request)
    user = authenticate_user(db, payload)
    access_token, refresh_token, csrf_token, expires_in = issue_session(db, user)
    _set_session_cookies(response, access_token, refresh_token, csrf_token, expires_in)
    _merge_guest_after_login(db, request, response, user)
    return AuthResponse(user=serialize_user(user), expires_in=expires_in)


@router.post("/refresh", response_model=AuthResponse)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)) -> AuthResponse:
    raw_refresh = request.cookies.get(REFRESH_COOKIE)
    if not raw_refresh:
        from fastapi import HTTPException

        from app.common.errors import error_body

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=error_body("INVALID_REFRESH_TOKEN", "Refresh token is invalid or expired."),
        )

    user, access_token, refresh_token, csrf_token, expires_in = rotate_refresh_token(db, raw_refresh)
    _set_session_cookies(response, access_token, refresh_token, csrf_token, expires_in)
    return AuthResponse(user=serialize_user(user), expires_in=expires_in)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, db: Session = Depends(get_db)) -> Response:
    revoke_refresh_token(db, request.cookies.get(REFRESH_COOKIE))
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_auth_cookies(response)
    return response


@router.get("/me", response_model=UserPublic)
def auth_me(current_user: User = Depends(get_current_user)) -> UserPublic:
    return serialize_user(current_user)


@router.post("/email/verify", response_model=UserPublic)
def verify_email(
    payload: EmailVerifyRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserPublic:
    enforce_auth_rate_limit(request)
    user = verify_email_otp(db, current_user, payload.code)
    return serialize_user(user)


@router.post("/email/resend", response_model=MessageResponse)
def resend_verification(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MessageResponse:
    enforce_auth_rate_limit(request)
    if current_user.email_verified:
        return MessageResponse(message="This email is already verified.")
    issue_email_otp(db, current_user, enforce_cooldown=True)
    return MessageResponse(message="A new verification code has been sent.")


@router.post("/password/forgot", response_model=MessageResponse)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> MessageResponse:
    enforce_auth_rate_limit(request)
    message = request_password_reset(db, payload.email)
    return MessageResponse(message=message)


@router.post("/password/reset", status_code=status.HTTP_204_NO_CONTENT)
def complete_password_reset(
    payload: ResetPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> Response:
    enforce_auth_rate_limit(request)
    reset_password(db, payload.token, payload.new_password)
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_auth_cookies(response)
    return response


@router.get("/google/start")
def google_start(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
    intent: str = "login",
    next: str | None = None,
) -> RedirectResponse:
    enforce_auth_rate_limit(request)
    try:
        require_google_oauth()
    except Exception:
        return _frontend_redirect("/login?error=google_not_configured")

    purpose = "link" if intent == "link" else "login"
    if purpose == "link" and current_user is None:
        return _frontend_redirect("/login?error=login_required")

    url = create_google_authorization_url(
        db,
        purpose=purpose,
        user_id=current_user.id if purpose == "link" and current_user else None,
    )
    redirect = RedirectResponse(url=url, status_code=status.HTTP_302_FOUND)
    destination = safe_internal_path(next, "")
    if purpose == "login" and destination:
        set_auth_next_cookie(redirect, destination)
    else:
        clear_auth_next_cookie(redirect)
    return redirect


@router.get("/google/callback")
def google_callback(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
) -> RedirectResponse:
    if error or not code or not state:
        return _frontend_redirect("/login?error=google_denied")

    try:
        require_google_oauth()
        oauth_state = consume_oauth_state(db, state)
        token_payload = exchange_google_code(code, oauth_state.code_verifier)
        id_token = token_payload.get("id_token")
        if not id_token:
            return _frontend_redirect("/login?error=google_invalid")
        claims = validate_google_id_token(id_token, nonce=oauth_state.nonce)
    except HTTPException as exc:
        error_code = "GOOGLE_CALLBACK_REJECTED"
        if isinstance(exc.detail, dict):
            error_code = str(exc.detail.get("error", {}).get("code") or error_code)
        logger.warning("Google callback rejected during token verification: %s", error_code)
        return _frontend_redirect("/login?error=google_invalid")
    except Exception:
        logger.exception("Google callback failed during token verification")
        return _frontend_redirect("/login?error=google_invalid")

    google_email = str(claims["email"]).strip().lower()
    linked = get_oauth_account(db, claims["sub"])

    if oauth_state.purpose == "link":
        if current_user is None or oauth_state.user_id != current_user.id:
            return _frontend_redirect("/login?error=login_required")
        if current_user.email != google_email:
            return _frontend_redirect("/account?error=google_email_mismatch")
        try:
            link_google_account(db, current_user, subject=claims["sub"], email=google_email)
        except Exception:
            return _frontend_redirect("/account?error=google_link_failed")
        return _frontend_redirect("/account?linked=google")

    if linked:
        user = db.get(User, linked.user_id)
        if user is None or not user.is_active:
            return _frontend_redirect("/login?error=google_invalid")
        access_token, refresh_token, csrf_token, expires_in = issue_session(db, user)
        path = post_login_path(user, request.cookies.get(AUTH_NEXT_COOKIE))
        redirect = _frontend_redirect(path)
        _set_session_cookies(redirect, access_token, refresh_token, csrf_token, expires_in)
        _merge_guest_after_login(db, request, redirect, user)
        clear_auth_next_cookie(redirect)
        return redirect

    existing = find_existing_email_user(db, google_email)
    if existing:
        pending_token = create_pending_google_link(db, claims)
        redirect = _frontend_redirect("/link-account")
        set_google_link_cookie(redirect, pending_token)
        return redirect

    user = create_google_user(db, claims)
    access_token, refresh_token, csrf_token, expires_in = issue_session(db, user)
    path = post_login_path(user, request.cookies.get(AUTH_NEXT_COOKIE))
    redirect = _frontend_redirect(path)
    _set_session_cookies(redirect, access_token, refresh_token, csrf_token, expires_in)
    _merge_guest_after_login(db, request, redirect, user)
    clear_auth_next_cookie(redirect)
    return redirect


@router.post("/google/link", response_model=UserPublic)
def confirm_google_link(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserPublic:
    raw_token = request.cookies.get(GOOGLE_LINK_COOKIE)
    if not raw_token:
        from fastapi import HTTPException

        from app.common.errors import error_body

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_body("GOOGLE_LINK_EXPIRED", "Google account linking expired. Start again."),
        )

    pending = consume_pending_google_link(db, raw_token)
    if current_user.email != pending.email:
        from fastapi import HTTPException

        from app.common.errors import error_body

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=error_body("GOOGLE_EMAIL_MISMATCH", "Sign in with the matching UrbanCart account to link Google."),
        )

    link_google_account(db, current_user, subject=pending.provider_subject, email=pending.email)
    clear_google_link_cookie(response)
    return serialize_user(current_user)
