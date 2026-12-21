from urllib.parse import quote, unquote, urlparse

from app.modules.users.models import User

AUTH_PATHS = {
    "/login",
    "/register",
    "/forgot-password",
    "/reset-password",
    "/verify-email",
    "/link-account",
}


def safe_internal_path(raw: str | None, fallback: str = "/") -> str:
    if raw is None:
        return fallback

    value = unquote(str(raw)).strip()
    if not value or len(value) > 500:
        return fallback
    if any(char in value for char in ("\\", "\n", "\r", "\t")):
        return fallback
    if not value.startswith("/") or value.startswith("//") or value.startswith("/\\"):
        return fallback

    parsed = urlparse(value)
    if parsed.scheme or parsed.netloc:
        return fallback

    path = parsed.path or "/"
    if not path.startswith("/") or path.startswith("//"):
        return fallback
    if ".." in path.split("/"):
        return fallback
    if path in AUTH_PATHS:
        return fallback

    query = f"?{parsed.query}" if parsed.query else ""
    return f"{path}{query}"


def read_auth_next(raw: str | None) -> str:
    if not raw:
        return "/"
    return safe_internal_path(unquote(raw.strip().strip('"')), "/")


def post_login_path(user: User, next_path: str | None = None) -> str:
    destination = read_auth_next(next_path)
    if not user.email_verified:
        if destination != "/":
            return f"/verify-email?next={quote(destination, safe='/?=&')}"
        return "/verify-email"
    if user.role == "admin":
        if destination.startswith("/admin"):
            return destination
        return "/admin"
    if destination.startswith("/admin"):
        return "/"
    return destination
