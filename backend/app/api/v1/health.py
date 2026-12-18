from fastapi import APIRouter, HTTPException, status

from app.common.errors import error_body
from app.core.database import check_database_connection

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready")
def health_ready() -> dict[str, str]:
    try:
        check_database_connection()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=error_body(
                "DATABASE_UNAVAILABLE",
                "PostgreSQL is not reachable.",
            ),
        ) from exc

    return {"status": "ok", "database": "connected"}
