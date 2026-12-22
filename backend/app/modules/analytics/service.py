from datetime import UTC, date, datetime, timedelta

from sqlalchemy import and_, case, func, select
from sqlalchemy.orm import Session

from app.modules.analytics.schemas import AnalyticsPoint, AnalyticsSummary, BestSeller, CategorySales
from app.modules.catalog.models import Category, Product, ProductVariant
from app.modules.inventory.service import get_low_stock_threshold
from app.modules.orders.models import Order, OrderItem
from app.modules.payments.models import PaymentRefund
from app.modules.users.models import User

COLLECTED_PAYMENT_STATUSES = ("paid", "partially_refunded", "refunded")


def _period_key(value: datetime | date | str) -> str:
    if hasattr(value, "date"):
        return value.date().isoformat()
    return str(value)[:10]


def _range(start: date | None, end: date | None) -> tuple[datetime, datetime, date, date]:
    today = datetime.now(UTC).date()
    end_date = end or today
    start_date = start or (end_date - timedelta(days=29))
    if start_date > end_date:
        start_date, end_date = end_date, start_date
    start_dt = datetime.combine(start_date, datetime.min.time(), tzinfo=UTC)
    end_dt = datetime.combine(end_date + timedelta(days=1), datetime.min.time(), tzinfo=UTC)
    return start_dt, end_dt, start_date, end_date


def get_analytics(db: Session, *, start: date | None, end: date | None, granularity: str) -> AnalyticsSummary:
    start_dt, end_dt, start_date, end_date = _range(start, end)
    grain = granularity if granularity in {"day", "week", "month"} else "day"
    in_range = (Order.created_at >= start_dt, Order.created_at < end_dt)

    total_orders = db.scalar(select(func.count()).select_from(Order).where(*in_range)) or 0
    cancelled_orders = db.scalar(select(func.count()).select_from(Order).where(*in_range, Order.status == "cancelled")) or 0
    paid_revenue = (
        db.scalar(
            select(func.coalesce(func.sum(Order.total_paise), 0)).where(
                *in_range,
                Order.payment_status.in_(COLLECTED_PAYMENT_STATUSES),
                Order.status != "cancelled",
                Order.is_test.is_(False),
            )
        )
        or 0
    )
    test_revenue = (
        db.scalar(
            select(func.coalesce(func.sum(Order.total_paise), 0)).where(
                *in_range,
                Order.payment_status.in_(COLLECTED_PAYMENT_STATUSES),
                Order.status != "cancelled",
                Order.is_test.is_(True),
            )
        )
        or 0
    )
    uncollected_cod = (
        db.scalar(
            select(func.coalesce(func.sum(Order.total_paise), 0)).where(
                *in_range,
                Order.payment_method == "cod",
                Order.payment_status == "pending",
                Order.status != "cancelled",
            )
        )
        or 0
    )
    refunded = (
        db.scalar(
            select(func.coalesce(func.sum(PaymentRefund.amount_paise), 0)).where(
                PaymentRefund.status == "processed",
                PaymentRefund.created_at >= start_dt,
                PaymentRefund.created_at < end_dt,
            )
        )
        or 0
    )
    customers = db.scalar(select(func.count()).select_from(User).where(User.role == "customer")) or 0
    threshold = get_low_stock_threshold(db)
    low_stock_ids = select(ProductVariant.product_id).where(
        ProductVariant.is_active.is_(True),
        ProductVariant.stock_quantity <= threshold,
    )
    low_stock_products = db.scalar(select(func.count()).select_from(Product).where(Product.id.in_(low_stock_ids))) or 0

    trunc = func.date_trunc(grain, Order.created_at)
    series_rows = db.execute(
        select(
            trunc.label("period"),
            func.count(Order.id),
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                Order.payment_status.in_(COLLECTED_PAYMENT_STATUSES),
                                Order.status != "cancelled",
                                Order.is_test.is_(False),
                            ),
                            Order.total_paise,
                        ),
                        else_=0,
                    )
                ),
                0,
            ),
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                Order.payment_status.in_(COLLECTED_PAYMENT_STATUSES),
                                Order.status != "cancelled",
                                Order.is_test.is_(True),
                            ),
                            Order.total_paise,
                        ),
                        else_=0,
                    )
                ),
                0,
            ),
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                Order.payment_method == "cod",
                                Order.payment_status == "pending",
                                Order.status != "cancelled",
                            ),
                            Order.total_paise,
                        ),
                        else_=0,
                    )
                ),
                0,
            ),
        )
        .where(*in_range)
        .group_by(trunc)
        .order_by(trunc)
    ).all()

    refund_trunc = func.date_trunc(grain, PaymentRefund.created_at)
    refund_rows = {
        _period_key(row[0]): int(row[1] or 0)
        for row in db.execute(
            select(refund_trunc, func.coalesce(func.sum(PaymentRefund.amount_paise), 0))
            .where(
                PaymentRefund.status == "processed",
                PaymentRefund.created_at >= start_dt,
                PaymentRefund.created_at < end_dt,
            )
            .group_by(refund_trunc)
        ).all()
    }

    series = []
    for period, count, paid, test, cod in series_rows:
        key = _period_key(period)
        series.append(
            AnalyticsPoint(
                period=key,
                order_count=int(count or 0),
                paid_revenue_paise=int(paid or 0),
                test_revenue_paise=int(test or 0),
                refunded_paise=int(refund_rows.get(key, 0)),
                uncollected_cod_paise=int(cod or 0),
            )
        )

    best_rows = db.execute(
        select(
            OrderItem.product_id,
            OrderItem.product_name,
            func.coalesce(func.sum(OrderItem.quantity), 0),
            func.coalesce(func.sum(OrderItem.line_total_paise), 0),
        )
        .join(Order, Order.id == OrderItem.order_id)
        .where(*in_range, Order.status != "cancelled")
        .group_by(OrderItem.product_id, OrderItem.product_name)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(8)
    ).all()

    category_rows = db.execute(
        select(
            Category.name,
            func.coalesce(func.sum(OrderItem.quantity), 0),
            func.coalesce(func.sum(OrderItem.line_total_paise), 0),
        )
        .join(Order, Order.id == OrderItem.order_id)
        .outerjoin(Product, Product.id == OrderItem.product_id)
        .outerjoin(Category, Category.id == Product.category_id)
        .where(*in_range, Order.status != "cancelled")
        .group_by(Category.name)
        .order_by(func.sum(OrderItem.line_total_paise).desc())
        .limit(8)
    ).all()

    return AnalyticsSummary(
        start=start_date,
        end=end_date,
        granularity=grain,
        total_orders=int(total_orders),
        paid_revenue_paise=int(paid_revenue),
        cancelled_orders=int(cancelled_orders),
        refunded_paise=int(refunded),
        customers=int(customers),
        low_stock_products=int(low_stock_products),
        test_revenue_paise=int(test_revenue),
        uncollected_cod_paise=int(uncollected_cod),
        series=series,
        best_sellers=[
            BestSeller(
                product_id=str(product_id) if product_id else None,
                product_name=name,
                quantity=int(quantity or 0),
                revenue_paise=int(revenue or 0),
            )
            for product_id, name, quantity, revenue in best_rows
        ],
        categories=[
            CategorySales(
                category_name=name or "Uncategorised",
                quantity=int(quantity or 0),
                revenue_paise=int(revenue or 0),
            )
            for name, quantity, revenue in category_rows
        ],
        generated_at=datetime.now(UTC),
    )
