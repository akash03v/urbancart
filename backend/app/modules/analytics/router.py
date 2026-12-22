from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.analytics.schemas import AnalyticsSummary
from app.modules.analytics.service import get_analytics
from app.modules.auth.dependencies import require_admin
from app.modules.users.models import User

router = APIRouter(prefix="/admin", tags=["admin-analytics"])


@router.get("/analytics", response_model=AnalyticsSummary)
def admin_analytics(
    db: Session = Depends(get_db),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    granularity: str = Query(default="day", max_length=10),
    _admin: User = Depends(require_admin),
) -> AnalyticsSummary:
    return get_analytics(db, start=start, end=end, granularity=granularity)
