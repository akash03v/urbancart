from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.modules.addresses.router import router as addresses_router
from app.modules.admin.router import router as admin_router
from app.modules.auth.router import router as auth_router
from app.modules.cart.router import router as cart_router
from app.modules.catalog.router import router as catalog_router
from app.modules.coupons.router import router as coupons_router
from app.modules.orders.admin_router import router as admin_orders_router
from app.modules.orders.router import router as orders_router
from app.modules.payments.router import router as payments_router
from app.modules.returns.admin_router import router as admin_returns_router
from app.modules.returns.router import router as returns_router
from app.modules.reviews.admin_router import router as admin_reviews_router
from app.modules.reviews.router import router as reviews_router
from app.modules.users.router import router as users_router
from app.modules.wishlist.router import router as wishlist_router
from app.modules.analytics.router import router as analytics_router
from app.modules.receipts.router import router as receipts_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(addresses_router)
api_router.include_router(admin_router)
api_router.include_router(admin_orders_router)
api_router.include_router(catalog_router)
api_router.include_router(cart_router)
api_router.include_router(wishlist_router)
api_router.include_router(coupons_router)
api_router.include_router(orders_router)
api_router.include_router(payments_router)
api_router.include_router(reviews_router)
api_router.include_router(admin_reviews_router)
api_router.include_router(returns_router)
api_router.include_router(admin_returns_router)
api_router.include_router(receipts_router)
api_router.include_router(analytics_router)
