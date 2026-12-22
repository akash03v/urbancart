from datetime import date, datetime

from pydantic import BaseModel


class AnalyticsPoint(BaseModel):
    period: str
    order_count: int
    paid_revenue_paise: int
    test_revenue_paise: int
    refunded_paise: int
    uncollected_cod_paise: int


class BestSeller(BaseModel):
    product_id: str | None
    product_name: str
    quantity: int
    revenue_paise: int


class CategorySales(BaseModel):
    category_name: str
    quantity: int
    revenue_paise: int


class AnalyticsSummary(BaseModel):
    start: date
    end: date
    granularity: str
    total_orders: int
    paid_revenue_paise: int
    cancelled_orders: int
    refunded_paise: int
    customers: int
    low_stock_products: int
    test_revenue_paise: int
    uncollected_cod_paise: int
    series: list[AnalyticsPoint]
    best_sellers: list[BestSeller]
    categories: list[CategorySales]
    generated_at: datetime
