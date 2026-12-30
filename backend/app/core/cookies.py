from fastapi import Response

from app.core.config import get_settings

ACCESS_COOKIE = "urbancart_access"
REFRESH_COOKIE = "urbancart_refresh"
CSRF_COOKIE = "urbancart_csrf"
CSRF_HEADER = "X-CSRF-Token"
GOOGLE_LINK_COOKIE = "urbancart_google_link"
AUTH_NEXT_COOKIE = "urbancart_auth_next"
GUEST_COOKIE = "urbancart_guest"
GUEST_COOKIE_MAX_AGE = 30 * 24 * 60 * 60


def _cookie_kwargs(*, httponly: bool, max_age: int, path: str = "/") -> dict:
    settings = get_settings()
    return {
        "httponly": httponly,
        "secure": settings.cookie_secure_flag,
        "samesite": settings.cookie_samesite_value,
        "max_age": max_age,
        "path": path,
    }


def set_auth_cookies(
    response: Response,
    *,
    access_token: str,
    refresh_token: str,
    csrf_token: str,
    access_max_age: int,
) -> None:
    settings = get_settings()
    refresh_max_age = settings.jwt_refresh_token_days * 24 * 60 * 60

    response.set_cookie(ACCESS_COOKIE, access_token, **_cookie_kwargs(httponly=True, max_age=access_max_age))
    response.set_cookie(
        REFRESH_COOKIE,
        refresh_token,
        **_cookie_kwargs(httponly=True, max_age=refresh_max_age, path="/api/v1/auth"),
    )
    response.set_cookie(CSRF_COOKIE, csrf_token, **_cookie_kwargs(httponly=False, max_age=refresh_max_age))


def set_csrf_cookie(response: Response, csrf_token: str) -> None:
    settings = get_settings()
    refresh_max_age = settings.jwt_refresh_token_days * 24 * 60 * 60
    response.set_cookie(CSRF_COOKIE, csrf_token, **_cookie_kwargs(httponly=False, max_age=refresh_max_age))


def set_google_link_cookie(response: Response, token: str) -> None:
    response.set_cookie(GOOGLE_LINK_COOKIE, token, **_cookie_kwargs(httponly=True, max_age=600))


def clear_google_link_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        GOOGLE_LINK_COOKIE,
        path="/",
        secure=settings.cookie_secure_flag,
        samesite=settings.cookie_samesite_value,
    )


def set_auth_next_cookie(response: Response, path: str) -> None:
    from urllib.parse import quote

    response.set_cookie(AUTH_NEXT_COOKIE, quote(path, safe=""), **_cookie_kwargs(httponly=True, max_age=600))


def clear_auth_next_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        AUTH_NEXT_COOKIE,
        path="/",
        secure=settings.cookie_secure_flag,
        samesite=settings.cookie_samesite_value,
    )


def set_guest_cookie(response: Response, token: str) -> None:
    response.set_cookie(GUEST_COOKIE, token, **_cookie_kwargs(httponly=True, max_age=GUEST_COOKIE_MAX_AGE))


def clear_guest_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        GUEST_COOKIE,
        path="/",
        secure=settings.cookie_secure_flag,
        samesite=settings.cookie_samesite_value,
    )


def clear_auth_cookies(response: Response) -> None:
    settings = get_settings()
    common = {
        "secure": settings.cookie_secure_flag,
        "samesite": settings.cookie_samesite_value,
    }
    response.delete_cookie(ACCESS_COOKIE, path="/", **common)
    response.delete_cookie(REFRESH_COOKIE, path="/api/v1/auth", **common)
    response.delete_cookie(CSRF_COOKIE, path="/", **common)
    response.delete_cookie(GOOGLE_LINK_COOKIE, path="/", **common)
    response.delete_cookie(AUTH_NEXT_COOKIE, path="/", **common)
