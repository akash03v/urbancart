import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.common.csrf import CsrfMiddleware
from app.common.errors import register_error_handlers
from app.core.config import get_settings, production_configuration_errors
from app.modules.media.router import router as media_router

settings = get_settings()
startup_errors = production_configuration_errors(settings)
if startup_errors:
    raise RuntimeError("Production configuration is incomplete: " + " ".join(startup_errors))

logger = logging.getLogger("urbancart")

app = FastAPI(
    title="UrbanCart API",
    version="0.1.0",
    docs_url="/docs" if settings.docs_enabled else None,
    redoc_url="/redoc" if settings.docs_enabled else None,
    openapi_url="/openapi.json" if settings.docs_enabled else None,
)

app.add_middleware(CsrfMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token", "Idempotency-Key", "X-Razorpay-Signature", "X-Razorpay-Event-Id"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    started = time.perf_counter()
    response = await call_next(request)
    duration_ms = int((time.perf_counter() - started) * 1000)
    logger.info("%s %s %s %sms", request.method, request.url.path, response.status_code, duration_ms)
    return response


register_error_handlers(app)
app.include_router(api_router, prefix="/api/v1")
app.include_router(media_router)
