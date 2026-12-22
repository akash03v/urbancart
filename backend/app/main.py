from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.common.csrf import CsrfMiddleware
from app.common.errors import register_error_handlers
from app.core.config import get_settings
from app.modules.media.router import router as media_router

settings = get_settings()

app = FastAPI(
    title="UrbanCart API",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(CsrfMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token", "Idempotency-Key", "X-Razorpay-Signature", "X-Razorpay-Event-Id"],
)

register_error_handlers(app)
app.include_router(api_router, prefix="/api/v1")
app.include_router(media_router)
